"""Unified logging + telemetry. ``setup_logging()`` is called once per
process; this module is also the ONLY instrumentation surface the app ever
grows — remote events ride the same logging calls, no separate SDK.

Format: ``HH:MM:SS LEVEL [module] message``, e.g.::

    09:12:03 INFO  [index.indexer] dataset ready
    09:12:04 INFO  [integration.rag] RAG upload ok · sheet.pdf · doc_id=5c7b…

Every process in the system (main app, DB viewers, agent service) logs
through ``logging.getLogger(__name__)``. Plain ``print()`` is banned in
app code — it has no timestamp, no level, and no module attribution.

Telemetry — a log call opts into the remote channel by setting ``track``
in its ``extra``::

    logger.info("skill installed",
                extra={"track": "skill.install", "skill": name})

``track`` as a string is the event name; ``track=True`` uses the
formatted message. Every other ``extra`` key rides along as payload.
The TrackHandler collects such records into an offline jsonl buffer and a
background thread batches them to the server's /telemetry endpoint.

Recording discipline — actions only, never content: filenames, paths,
document content, financial figures, chat text and API keys must never
reach a track call. Allowed payload values: ids (conv/task/skill names),
whitelisted enums (provider/model/platform names), counts, durations,
result states.

Consent lives in settings.yaml (``telemetry.enabled``, default on, with
the login flow carrying the ToS/Privacy agreement); ``start_track_upload``
checks it before anything collects or sends.

Console + file: the terminal is the primary log viewer; a rotating file
at ``runtime.log`` (UTF-8, ``errors="replace"``) feeds the in-app Console
panel so the LO can watch output without leaving the window. Level
defaults to INFO; set ``LOG_LEVEL=DEBUG`` to see high-frequency chatter
(task-status polling etc.).

Console cosmetics — a fixed emoji vocabulary gives key lifecycle lines a
scannable head (📥 pull 📦 commit 📤 push ✏️ edit ➕ created 🗑️ deleted
🚚 moved ⬆️ uploaded ♻️ restored 👤 client 🧩 skill 🖋️ clerk 🧠 RAG
🌐 KG 💾 memory). Cosmetic only: emoji are NOT event markers, NOT a
filter criterion, and never part of the telemetry channel — the ``track``
extra is the only opt-in. Never decorate a message with emoji outside
this vocabulary.
"""
from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
import os
import platform
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

_CONFIGURED = False


def setup_logging() -> None:
    """Configure the root logger. Idempotent — safe to call from every
    process (and more than once)."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True

    # Pad level names to a fixed width so the message column lines up.
    logging.addLevelName(logging.DEBUG, "DEBUG")
    logging.addLevelName(logging.INFO, "INFO ")
    logging.addLevelName(logging.WARNING, "WARN ")
    logging.addLevelName(logging.ERROR, "ERROR")

    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    if level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        level = "INFO"

    # Windows consoles default to the ANSI codepage — force UTF-8 so a
    # stray non-ASCII message can't crash the handler.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass  # piped/odd stdout — best effort only

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%H:%M:%S",
    ))

    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)

    # File handler — feeds the in-app Console panel. Rotates at 2 MB, keeps
    # one backup so the file never grows unbounded.
    try:
        log_file = Path(__file__).resolve().parent / "runtime.log"
        fh = RotatingFileHandler(str(log_file), maxBytes=2 * 1024 * 1024,
                                 backupCount=1, encoding="utf-8", errors="replace")
        fh.setFormatter(logging.Formatter(
            fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
            datefmt="%H:%M:%S",
        ))
        fh.setLevel(level)
        root.addHandler(fh)
        # Start-of-session marker so the console panel shows a clean boundary
        logging.getLogger(__name__).info("logging to %s", log_file)
    except Exception:
        pass  # disk full / permission weird — the console handler still works

    # Third-party noise: we only care when these actually fail.
    for noisy in ("httpx", "httpcore", "uvicorn", "watchdog", "fakeredis"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    # Telemetry buffering — any process that logs may carry track-marked
    # records (main app, agent service). Consent is checked right here so an
    # opt-out means no handler at all. The upload thread itself is started
    # only by the main process via start_track_upload(); child processes
    # just share the buffer file. A child started before an opt-out keeps
    # its handler until it restarts — accepted in exchange for zero
    # per-record settings reads.
    try:
        _ensure_track_handler()
    except Exception:
        pass


# ── Telemetry channel ──
#
# Everything below is inert until start_track_upload() is called AND
# settings.yaml's telemetry.enabled is true (default). Off means: no
# handler, no thread, no local file.

_RESERVED_EXTRA = {"track"}
# Attributes some formatters inject at emit time — noise for event lines.
_FORMATTER_ATTRS = {"asctime", "relativeCreated", "msecs"}
_SALT = "law-work-v1"  # fixed, public in the binary — the hash only
                            # needs to be stable, not secret
_UPLOAD_FIRST_DELAY = 30
_UPLOAD_INTERVAL = 30 * 60
_MAX_BATCH = 500

_ctx_lock = threading.Lock()
_track_ctx: dict = {}
_events_path: Path | None = None
_uploader: threading.Thread | None = None
_stop = threading.Event()


def _telemetry_dir() -> Path:
    """All app data lives under ~/LawWork — the buffer sits next to
    settings/ and the work repo instead of an OS app-data dir, so nothing
    about this app is scattered across the machine (user decision)."""
    d = Path.home() / "LawWork" / "telemetry"
    d.mkdir(parents=True, exist_ok=True)
    _migrate_legacy_buffer(d)
    return d


def _migrate_legacy_buffer(new_dir: Path) -> None:
    """One-shot: the buffer used to live in the OS app-data dir. Carry any
    not-yet-uploaded events over so the device line keeps its backlog.
    Idempotent by construction — once the legacy file is gone this is a
    single exists() check."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        legacy = base / "LawWork" / "telemetry" / "events.jsonl"
    elif sys.platform == "darwin":
        legacy = (Path.home() / "Library" / "Application Support"
                  / "Law Work" / "telemetry" / "events.jsonl")
    else:
        legacy = Path.home() / ".law-work" / "telemetry" / "events.jsonl"
    if not legacy.exists():
        return
    try:
        with open(new_dir / "events.jsonl", "a", encoding="utf-8") as dst, \
                open(legacy, "r", encoding="utf-8", errors="replace") as src:
            dst.write(src.read())
        legacy.unlink()
        legacy.parent.rmdir()  # leaves no empty husk behind; fails harmlessly
    except OSError:
        pass  # old buffer stranded — never fatal, it only delays analytics


def _settings_dir() -> Path:
    return Path.home() / "LawWork" / "settings"


def _machine_fingerprint() -> str | None:
    """Stable OS-level machine identifier; None when unavailable."""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as key:
                return str(winreg.QueryValueEx(key, "MachineGuid")[0])
        if sys.platform == "darwin":
            out = subprocess.run(
                ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
                capture_output=True, text=True, timeout=10).stdout
            for line in out.splitlines():
                if "IOPlatformUUID" in line:
                    return line.split('"')[-2]
    except Exception:
        pass
    return None


def install_id() -> str:
    """The anonymous device id: sha256(machine fingerprint + salt), cached
    on disk. A wiped settings dir recomputes the SAME id, so the device
    line survives; only a fresh OS/machine starts a new one. What leaves
    this box is the one-way hash, never the raw fingerprint. Machines the
    fingerprint can't be read from fall back to a random uuid on disk."""
    import hashlib
    cache = _settings_dir() / "install_id.txt"
    try:
        cached = cache.read_text(encoding="utf-8").strip()
        if cached:
            return cached
    except OSError:
        pass
    raw = _machine_fingerprint()
    value = (hashlib.sha256(f"{raw}:{_SALT}".encode()).hexdigest()
             if raw else uuid.uuid4().hex)
    try:
        _settings_dir().mkdir(parents=True, exist_ok=True)
        cache.write_text(value, encoding="utf-8")
    except OSError:
        pass
    return value


def set_track_context(**kv) -> None:
    """Global key/values attached to every tracked event (e.g. user_id
    after login)."""
    with _ctx_lock:
        _track_ctx.update(kv)


def clear_track_context(*keys: str) -> None:
    """Drop context keys (all of them when none are named)."""
    with _ctx_lock:
        if keys:
            for k in keys:
                _track_ctx.pop(k, None)
        else:
            _track_ctx.clear()


class TrackHandler(logging.Handler):
    """Collects records carrying extra["track"] into the offline jsonl
    buffer. Never raises — telemetry must not be able to hurt the app."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            track = getattr(record, "track", None)
            if not track or _events_path is None:
                return
            event = record.getMessage()
            payload = {k: v for k, v in record.__dict__.items()
                       if k not in logging.makeLogRecord({}).__dict__
                       and k not in _RESERVED_EXTRA
                       and k not in _FORMATTER_ATTRS
                       and k not in ("message", "taskName")}
            line = {
                "ts": datetime.fromtimestamp(
                    record.created, tz=timezone.utc).isoformat(timespec="seconds"),
                "v": _app_version(),
                "os": f"{platform.system()} {platform.release()}",
                "frozen": bool(getattr(sys, "frozen", False)),
                "lvl": record.levelname.strip(),
                "mod": record.name,
                "e": str(event)[:300],
                **payload,
            }
            with _ctx_lock:
                if _track_ctx:
                    line.update(_track_ctx)
            with open(_events_path, "a", encoding="utf-8", errors="replace") as f:
                f.write(json.dumps(line, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass  # by design — see class docstring


def _app_version() -> str:
    try:
        from config import app_version
        return app_version()
    except Exception:
        return "unknown"


def _telemetry_enabled() -> bool:
    """settings.yaml says yes unless it explicitly says no."""
    try:
        from settings import store
        block = store.section(store.load(), "telemetry")
        return bool(block.get("enabled", True))
    except Exception:
        return False  # unreadable settings → stay quiet


def _ensure_track_handler() -> bool:
    """Mount the buffering handler once, only while telemetry is enabled.
    setup_logging calls it in every process (buffering); start_track_upload
    calls it in the main process before starting the uploader."""
    global _events_path
    if not _telemetry_enabled():
        return False
    root = logging.getLogger()
    if any(isinstance(h, TrackHandler) for h in root.handlers):
        # A surviving handler with a stale path (disable_track cleared it)
        # must be re-pointed, or buffering silently stays dead.
        if _events_path is None:
            try:
                _events_path = _telemetry_dir() / "events.jsonl"
            except OSError:
                return False
        return True
    try:
        _events_path = _telemetry_dir() / "events.jsonl"
    except OSError:
        return False
    root.addHandler(TrackHandler())
    return True


def start_track_upload() -> None:
    """Idempotent opt-in gate, called from app.py: makes sure the buffering
    handler is mounted (it usually already is via setup_logging) and starts
    the upload thread — main process only, children just share the buffer.
    When telemetry is disabled, any dormant buffer left over from an
    enabled session is wiped too — "off" must mean no telemetry data waits
    on disk, no matter how the switch was flipped (UI or hand-edited
    settings.yaml)."""
    global _uploader
    if not _ensure_track_handler():
        try:
            (_telemetry_dir() / "events.jsonl").unlink(missing_ok=True)
        except OSError:
            pass
        return
    if _uploader is not None:
        return
    _stop.clear()
    _uploader = threading.Thread(target=_upload_loop, daemon=True,
                                 name="telemetry-upload")
    _uploader.start()


def stop_track_upload() -> None:
    """Best-effort final flush, then the handler comes off."""
    global _events_path, _uploader
    if _uploader is None:
        return
    _stop.set()
    try:
        _upload_once()
    except Exception:
        pass
    root = logging.getLogger()
    for h in list(root.handlers):
        if isinstance(h, TrackHandler):
            root.removeHandler(h)
    _events_path = None
    _uploader = None


def disable_track() -> None:
    """The user flipped the switch off: stop, detach, and delete the local
    buffer — "off" must mean nothing waits to leave this machine. The
    handler comes off unconditionally: stop_track_upload only tears down
    when an uploader thread exists, but a buffer-only process still has
    the handler from setup_logging."""
    global _events_path
    stop_track_upload()
    root = logging.getLogger()
    for h in list(root.handlers):
        if isinstance(h, TrackHandler):
            root.removeHandler(h)
    try:
        if _events_path is not None:
            _events_path.unlink(missing_ok=True)
    except OSError:
        pass
    _events_path = None


def _upload_once() -> None:
    path = _events_path
    if path is None or not path.exists() or path.stat().st_size == 0:
        return
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    valid: list[str] = []
    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            json.loads(raw)
            valid.append(raw)
        except ValueError:
            pass  # torn write from another process — drop it
    if not valid:
        path.unlink(missing_ok=True)
        return
    try:
        import httpx
        from config import SERVICES
        batch = valid[:_MAX_BATCH]
        res = httpx.post(
            f"{SERVICES.auth_service_url.rstrip('/')}/telemetry",
            json={"install_id": install_id(),
                  "lines": [json.loads(l) for l in batch]},
            timeout=15)
        if res.status_code == 200:
            rest = valid[_MAX_BATCH:]
            path.write_text("\n".join(rest) + "\n" if rest else "",
                            encoding="utf-8")
    except Exception:
        pass  # offline or server down — the buffer keeps everything


def _upload_loop() -> None:
    """First try shortly after boot (the network needs a moment), then a
    quiet half-hour cadence. Every failure is invisible and retried."""
    _stop.wait(_UPLOAD_FIRST_DELAY)
    while not _stop.is_set():
        try:
            _upload_once()
        except Exception:
            pass
        _stop.wait(_UPLOAD_INTERVAL)
