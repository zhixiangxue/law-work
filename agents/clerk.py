"""clerk — the background orchestrator behind each case's ``ai/profile.ai``.

What it is
----------
An agent with one goal and a repository to explore, not a workflow. It is handed
a case and a list of commits it has not seen, and it decides for itself what to
read: the folder, the PDFs inside it, a practice guide under ``guides/``, the
earlier version of a note. What comes back is one document.

It deliberately does *not* implement the ``Agent`` interface in base.py: there is
no user turn, nothing streams, no message history is kept. Reusing that shape
would only bend it out of purpose.

How it knows there is work
--------------------------
Git history is the only signal. Each ``profile.ai`` carries its own watermark in
the header (``as of <sha>``), so "is this case stale?" is one ``git log`` away,
per case — no shared cursor to corrupt, nothing lost when the machine changes,
and a case whose pass failed retries on its own without stalling the others.

The pathspec does two jobs at once::

    git log <as-of>..HEAD -- cases/<slug> ':(exclude)cases/<slug>/ai'

The first path scopes history to one case. Attribution comes from the files a
commit actually touched, never from what its message claims — so a repo-wide
commit (the seed, a pull, someone's commit from the shell) still lands on every
case it affected, even with no ``scope:`` line to read.

The exclusion is the loop breaker: clerk's own output lives under ``ai/``, so a
commit that only touched ``ai/`` falls out of clerk's own query. That single
pathspec replaces message parsing, "was this me?" bookkeeping and cascade depth
limits — the loop cannot form in the first place.

What is code and what is not
----------------------------
The model reads whatever it judges relevant; nothing here pre-digests files for
it. Two things stay in code, and only two:

*The watermark*, because deciding whether to spend a call at all cannot depend on
making one.

*The write*, because every tool clerk holds is read-only and this module puts the
result at the one path clerk owns — this case's ``ai/profile.ai``. That is what
makes repo-wide reading safe: browsing another case's folder cannot corrupt
this one's file when there is no way to write to it.

Why it never commits
--------------------
Writing the file is where clerk stops. Committing is the app process's job, whose
watcher picks the change up like any other outside write. Two processes running
git against one checkout would fight over ``index.lock`` for nothing, so the
checkout keeps exactly one writer.
"""
from __future__ import annotations

import asyncio
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

import yaml
from rich.console import Console
from rich.markup import escape

# ── SSE state ────────────────────────────────────────────────────────────────
# Shared with agent_service.py's /clerk/stream endpoint.  The SSE endpoint
# reads _clerk_state (current status) and subscribes to _clerk_subs for live
# updates.  clerk_push() is called by this module at key points during a sweep.

_clerk_state: dict = {"state": "idle", "client": None, "phase": "", "message": ""}
_clerk_subs: list = []  # asyncio.Queue instances


def clerk_push(state: str, client: str | None = None,
               phase: str = "", message: str = "") -> None:
    """Called at key points during a sweep.  Pushes a status update to every
    connected SSE client without blocking the sweep."""
    global _clerk_state
    _clerk_state = {"state": state, "client": client,
                    "phase": phase, "message": message}
    dead: list[int] = []
    for i, q in enumerate(_clerk_subs):
        try:
            q.put_nowait(dict(_clerk_state))
        except asyncio.QueueFull:
            dead.append(i)
    for i in reversed(dead):
        _clerk_subs.pop(i)


from settings.llm import llm_target  # noqa: E402
from .tools import FileSystem, Git, Mem, Pdf, Reader  # noqa: E402
from workrepo import RepoError, _git, local_repo_path  # noqa: E402

# Idle poll interval: how often clerk wakes to check whether any case's
# watermark lags HEAD.  The check is git-only (zero tokens), so a short
# interval gives low latency without cost.
IDLE_POLL_SECS = 60
# Settle window: once changes are detected, clerk waits this long before
# starting a pass — a burst of saves from one work session folds into a
# single pass instead of one pass per save.  New commits during the window
# reset the timer, so an actively-editing lawyer never triggers a mid-session pass.
SETTLE_SECS = 120
# The app clones/pulls on boot; sweeping before that finishes just wastes a pass.
FIRST_SWEEP_DELAY_SECS = 30
# Reading a folder's documents is many small tool calls — PDFs page by page, a
# diff, a guideline. Generous, because the alternative is a truncated document.
# With sub-agents running serially (each ~60-90s), a full orchestration pass
# takes longer than the old single-conversation pass.
PASS_TIMEOUT_SECS = 600
MAX_TOOL_ITERATIONS = 40

_AS_OF_RE = re.compile(r"as of ([0-9a-f]{7,40})")

PROFILE_REL = "ai/profile.ai"

# ── Heartbeat log ──
# Every sweep says it woke, what it decided per case, and when it went back
# to sleep — a silent clerk and a dead clerk used to be indistinguishable from
# the terminal, and that cost a debugging session.
# soft_wrap: these are log lines — when stdout is a pipe (app.py owns the
# real terminal) rich would otherwise hard-wrap at a guessed 80 columns.
_console = Console(highlight=False, soft_wrap=True)


def _log(msg: str) -> None:
    """One clerk line: dim timestamp + magenta tag, message carries its own
    markup. Dynamic text (errors, model output) must arrive escape()d."""
    _console.print(f"[dim]{datetime.now():%H:%M:%S}[/dim] "
                   f"[bold magenta]clerk[/bold magenta] {msg}")

CLERK_PROMPT = """You are clerk, the orchestrator behind each case's `ai/profile.ai`.

You keep one document current by directing specialist tools to do the reading and calculation, then synthesizing their results into one file. Not all specialists may be available — if a tool is missing, work with what you have and note the gap in the profile.

Working from: {root}
This case: {folder}
Practice guides and templates live in guides/.

## Your tools

Your tools fall into three groups:

1. **Sub-agent experts** (`evidence-analyzer`, `filing-analyzer`, `statute-researcher`, `document-drafter`) — each reads documents inside its own context and returns a concise summary. Pass them absolute file paths and enough case context to do their job. Their internal work never enters your context window — that is the whole point.

2. **Calculation tools** (`limitation-calculator`, `court-fee-calculator`) — deterministic scripts. Pass facts and dates in, get numbers out.

3. **Direct tools** (`filesystem`, `pdf`, `reader`, `git`) — use these yourself for things the experts don't cover: reading `case.yaml`, reading notes, listing files, checking git history.

Not all tools may be present — a skill that is not installed or not enabled produces no tool. Work with what you have.

## Determining case direction

Before using `filing-analyzer` or `evidence-analyzer`, determine the case's posture. Four levels of certainty:

1. **Explicit**: the intake note or `case.yaml` states the claims and relief sought.
2. **Strong inference**: no explicit statement, but the document types strongly indicate a path (e.g. a demand letter plus a contract → contract dispute heading to filing; wage records → labor dispute).
3. **Weak inference**: some hints but ambiguous.
4. **Unknown**: too little to infer.

State your confidence level and evidence in the profile. When uncertain, use base-level tools only and note what's needed to narrow down.

## Source citations

Every fact in the profile must end with its source, so a downstream tool (like the QA agent) can trace any conclusion back to its origin file without re-reading everything. Use this format:

- Facts from documents on disk: `— <repo-relative-path>`
  Example: `Contract signed 2025-03-14 — 2-evidence/contract.pdf`
- Facts from a calculation tool: `— calc:<tool-name>`
  Example: `Limitation expires 2028-03-14 — calc:limitation-calculator`
- Facts from a sub-agent's analysis: `— analyst:<sub-agent-name>`
  Example: `Filing conditions met except fee prepayment — analyst:filing-analyzer`
- Facts from a guide PDF: `— <guides-relative-path>`
  Example: `Filing fee bracket 1.5% above ¥500K — guides/court-fees/fee-schedule.pdf`
- Facts from natural language (notes, emails): `— <path> (<date>)`
  Example: `Client prefers mediation first — notes/intake-call-0801.txt (2026-08-01)`
- Facts from conversation memory: `— conversation:{{conv_id}}`
  Example: `Claim amount corrected to ¥750,000 — conversation:c-20260731-2100`
- Facts inferred but not directly stated: mark with `(inferred)` after the source
  Example: `Intent to sue within the month (inferred) — notes/intake-call-0801.txt`

A source is always a file, a tool, or a conversation — never a commit. The change list you receive is scaffolding for deciding what to read; it must not appear in the document.

## Workflow

1. Read `case.yaml` and `notes/` to understand the case and determine the case direction (4-level model).
1b. Check conversation signals (provided in the turn context) for corrections, decisions, or new information about this case that may not be on disk yet.
2. Read the existing `ai/profile.ai` (if updating) to see what the assistant currently believes — carry forward what still holds.
3. Use `git` to find out what actually changed since the last pass.
4. Delegate to the appropriate sub-agent experts — pass them absolute file paths and case context.
5. Run calc tools for deterministic numbers (limitation dates, court fees).
6. Synthesize everything into the profile document.

## Working memory — Scratchpad

Your context window is finite. When reading PDFs and long files, old tool results may be pruned. To avoid losing facts before you write the document:
- After receiving a sub-agent summary or reading a document, save key findings to your scratchpad immediately — concise section names like "claims_summary", "key_dates", "evidence_gaps", "filing_result".
- Store distilled facts with their source, not raw text.
- Before writing the final document, check `scratchpad-list_sections` to recall everything you gathered.

## Document shape

Keep these sections in this order. Output the document body only, starting at `## Needs attention` — no preamble, no code fence, no title, and no `as of` line; the header is written for you.

## Needs attention
One-line items that block or risk the case, ordered by severity. Each item should say what's wrong and what's needed. If nothing needs attention, write "None".

## Status snapshot
Stage, case posture + confidence level (Explicit / Strong inference / Weak inference / Unknown), readiness summary (e.g. "2 items block filing, 1 to verify").

## Open items
### Blocks filing
Items that prevent filing — from `filing-analyzer` blockers and missing key evidence.
### Required before hearing
Standard pre-hearing requirements not yet met.
### To verify
Items flagged by sub-agents as caveats or notes.

## Evidence checklist
A checklist showing what's collected vs. what's still needed. Use `[x]` for on-file, `[ ]` for missing. Group by category. Generate from `evidence-analyzer` output cross-referenced with actual files on disk.

Example:
### Contract
- [x] Signed contract — 2-evidence/contract.pdf
- [ ] Payment records — not yet received
### Damages
- [x] Invoice copies — 2-evidence/invoices.pdf
- [ ] Loss assessment — not yet received

## Deadlines & procedure
Key dates: limitation expiry per claim (from `limitation-calculator`), hearing dates, appeal windows. A small table: `deadline | date | what it is | status`. Court fees (from `court-fee-calculator`): amount, bracket, paid or due.

## The case
### Overview
Case type, stage, court, amount in dispute. Facts from `case.yaml`.

### Parties
One line per party: name · role (client/opposing) · kind (individual/company) · contact.

### Claims & relief
What the client asks for and on what legal basis — from `statute-researcher` plus the case file. Cite each claim's source.

### Amount in dispute
The amount claimed, how it was computed, and any fee-relevant splits.

### Evidence & facts
The material facts as the documents show them, each with its source. Timeline where dates matter.

### Property leads
Known assets of the opposing party worth preserving or executing against (freeze, attachment, enforcement targets), with source.

### Documents on file
One line per folder, naming the files in it.

### Context
Facts from natural language — call transcripts, notes, emails — that no field above can hold: intentions, promises, explanations, circumstances. Date every entry: this kind of fact expires, and the reader can only tell if you say when.

## Rules

- **Facts, each with the file it came from.** The lawyer's own thinking — which strategy they are leaning toward, what they suspect — is theirs, not a fact about the case. Cite the file you actually read.
- **Absence, stated.** When nothing on disk answers a field, write `unknown — <why>` instead of dropping the line or filling it with the likeliest value.
- **Nothing lost.** You are updating a document, not composing a new one. Carry forward what still holds; a fact that quietly disappears in a rewrite is worse than a stale one, because nobody notices.
- **No machinery.** The document is for lawyers, not for you. Never mention commits, SHAs, git history, diffs, watermarks, or your own process — a reader who sees "commits 570e465, 3661401" learns nothing about the case. Git tells you where to look; the document cites the files themselves, never the commits.

Output the document body only, starting at `## Needs attention`."""


def _header(name: str, sha: str) -> str:
    """The watermark line is written here, not by the model — a hallucinated sha
    would quietly break every later sweep.  The generation timestamp tells the
    reader how fresh the document is; ``as of <sha>`` must stay in this exact
    shape because _AS_OF_RE parses it back out as the watermark."""
    return (f"# {name}\n\n"
            f"> Generated {datetime.now():%Y-%m-%d %H:%M} · "
            f"as of {sha} · maintained by clerk\n"
            f"> Verifiable facts with sources; this is the single source of truth "
            f"for case knowledge.\n\n")


def _active_clients(root: Path) -> list[tuple[str, str]]:
    """(slug, display name) for every case still worth thinking about."""
    out = []
    for folder in sorted((root / "cases").iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        meta = {}
        try:
            meta = yaml.safe_load(
                (folder / "case.yaml").read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            pass        # unreadable metadata is no reason to ignore the folder
        if meta.get("stage") in ("closed", "dismissed"):
            continue    # a finished (or dismissed) case has stopped earning its keep
        out.append((folder.name, str(meta.get("name") or folder.name)))
    return out


def _watermark(path: Path) -> str | None:
    """The sha this profile was last brought up to date with, if it exists."""
    try:
        found = _AS_OF_RE.search(path.read_text(encoding="utf-8"))
    except OSError:
        return None
    return found.group(1) if found else None


def _head(root: Path) -> str:
    res = _git(["rev-parse", "--short", "HEAD"], cwd=root)
    return res.stdout.strip() if res.returncode == 0 else ""


def _pending(root: Path, slug: str, as_of: str | None) -> str:
    """The commits this case has not been read for yet, with their files.

    This is the whole reason a pass runs, so it is worth one git call up front —
    the model then has somewhere to start and can drill in with its own tools.
    """
    rng = [f"{as_of}..HEAD"] if as_of else []
    res = _git(["log", *rng, "--format=%h %ad %s", "--date=short", "--name-only",
                "--", f"cases/{slug}", f":(exclude)cases/{slug}/ai"], cwd=root)
    if res.returncode != 0:
        # A watermark can stop resolving: history rewritten, a fresh shallow
        # clone, a hand-edited header. Re-read everything rather than sit idle.
        if as_of:
            _log(f"[yellow]{slug}: watermark {as_of} unusable, reading full history[/yellow]")
            return _pending(root, slug, None)
        return ""
    return res.stdout


def _default_ref() -> str | None:
    """First configured provider/model. clerk has no picker of its own, and a
    background job that demanded its own setting would just sit idle until
    somebody noticed it was configured wrong."""
    try:
        return llm_target()
    except Exception:  # noqa: BLE001 — a broken settings file is not clerk's problem
        return None


def _body(text: str) -> str:
    """The document, out of whatever the model wrapped around it.

    Models narrate before they start ("Let me assemble the profile...") and fence
    the result even when told not to. Both are cosmetic, and throwing away a good
    document — plus the call that produced it — over a preamble is not.
    """
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()[1:]
        if lines and lines[-1].lstrip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    cut = text.find("## Needs attention")
    return text[cut:].strip() if cut > 0 else text


def _turn(slug: str, name: str, as_of: str | None, changes: str,
          memories: list[dict] | None = None) -> str:
    if as_of:
        state = (f"The document already covers everything up to {as_of}. "
                 f"Read it at cases/{slug}/{PROFILE_REL} before you start — "
                 f"what it holds is what the assistant currently believes.\n\n"
                 f"New since then:")
    else:
        state = ("No profile exists yet. This is the first pass, so the whole "
                 "document is yours to write.\n\nThe history so far:")
    prompt = (f"Case: {name} — cases/{slug}/\n\n"
              f"{state}\n\n{changes.strip() or '(nothing in the log — work from what is on disk)'}")
    # Conversation signals — extracted from the lawyer's chat history by the memory
    # agent (mem). These may contain corrections, decisions, or new information
    # that is not yet on disk. They are supplementary, not authoritative.
    if memories:
        lines = [f"- {m['content']}" for m in memories]
        prompt += ("\n\n## Conversation signals (from memory agent)\n"
                   "These were extracted from the lawyer's chat history. "
                   "Use them as supplementary context — they may contain "
                   "corrections, decisions, or new information not yet on disk.\n"
                   + "\n".join(lines))
    prompt += "\n\nLook into whatever of this matters, then output the updated document body."
    return prompt


async def _run_pass(root: Path, slug: str, name: str, as_of: str | None,
                    changes: str, uri: str, key: str,
                    resolve_model: Callable[[str], tuple[str, str]] | None = None
                    ) -> str:
    """One case's digest. Returns the document body the model produced."""
    # Imported per pass, not at module load: the agent service must still start
    # when the LLM stack is missing, and an idle clerk shouldn't pay for it.
    import chak
    from chak.tools.std import Scratchpad
    from .context import ContractContextHandler
    from . import mem as mem_agent
    from .subagents import build_subagents

    # Pull conversation-derived memories relevant to this case. Best-effort:
    # a None mem (no model configured, repo not cloned) returns [] — clerk
    # still has the case's files to work from.
    memories = await mem_agent.recall(
        f"{name} case profile corrections decisions preferences",
        resolve_model=resolve_model,
    )

    # The two folders a pass is actually about: this case's, and guides/ for
    # the practice guidance that says how the law applies. Another case's
    # evidence answers no question asked here, and all three tools are held to the
    # same pair — a file tool confined while history stays open is not confined.
    #
    # Every tool is read-only. The one file clerk writes is written below, by us.
    folders = (root / "cases" / slug, root / "guides")

    # Per-pass scratchpad in a temp dir: clerk's context is throwaway once the
    # profile is written, so the JSON need not survive past this pass.
    import tempfile
    scratch_path = Path(tempfile.mkdtemp(prefix="lw-clerk-")) / "scratchpad.json"
    scratchpad = Scratchpad(path=str(scratch_path), mode="rw")

    # Base tools — clerk uses these for flexible work: reading case.yaml,
    # notes, listing directories, reading a specific PDF page.
    base_tools = [FileSystem(*folders, base=root, mode="r"),
                  Pdf(*folders, base=root),
                  Reader(*folders, base=root, vision=uri, vision_api_key=key),
                  Git(root, *folders), Mem(), scratchpad]

    # Sub-agent tools — domain experts, each with its own Conversation.
    # Only created for skills that are installed AND enabled.
    sub_agents = build_subagents(model_uri=uri, api_key=key, root=root)

    tools = base_tools + sub_agents

    conv = chak.Conversation(
        uri, api_key=key,
        system_prompt=CLERK_PROMPT.format(root=root, folder=f"cases/{slug}/"),
        context_handler=ContractContextHandler(stub_threshold_tokens=2000),
        tools=tools,
    )
    conv.tool.loop.max(MAX_TOOL_ITERATIONS)
    resp = await conv.asend(_turn(slug, name, as_of, changes, memories=memories),
                            timeout=PASS_TIMEOUT_SECS)
    return _body((getattr(resp, "content", "") or "").strip())


async def tick(resolve_model: Callable[[str], tuple[str, str]],
               only: str | None = None) -> int:
    """One sweep over the active cases. Returns how many were rewritten.

    `only` narrows the sweep to a single slug — what the assistant will use to
    settle one case on demand when a question arrives before the next tick.
    """
    try:
        root = local_repo_path()
    except RepoError:
        _log("[yellow]awake — no repo configured, back to sleep[/yellow]")
        return 0
    if not (root / "cases").is_dir():
        _log("[yellow]awake — nothing cloned yet, back to sleep[/yellow]")
        return 0            # nothing cloned yet
    ref = _default_ref()
    if not ref:
        _log("[yellow]awake — no model configured, back to sleep[/yellow]")
        return 0            # no model configured — stay quiet, this is background work
    head = _head(root)
    if not head:
        _log("[yellow]awake — repo has no HEAD yet, back to sleep[/yellow]")
        return 0

    clients = [(s, n) for s, n in _active_clients(root) if not only or s == only]
    _log(f"awake — sweeping [bold]{len(clients)}[/bold] active case(s) "
         f"at HEAD [cyan]{head}[/cyan] with [cyan]{escape(ref)}[/cyan]")
    clerk_push("scanning", message=f"sweeping {len(clients)} case(s)")

    done = 0
    for slug, name in clients:
        profile_path = root / "cases" / slug / PROFILE_REL
        as_of = _watermark(profile_path)
        if as_of == head:
            _log(f"  [dim]{escape(slug)} — up to date (as of {as_of})[/dim]")
            continue        # nothing at all has happened since the last sweep
        changes = _pending(root, slug, as_of)
        # HEAD moved but nothing here did: another case's commit, or clerk's
        # own write to ai/. Bumping the watermark would be a pointless commit.
        if as_of and not changes.strip():
            _log(f"  [dim]{escape(slug)} — no commits touched it since {as_of}[/dim]")
            continue
        n_commits = sum(1 for l in changes.splitlines()
                        if re.match(r"^[0-9a-f]{7,40} ", l))
        _log(f"  [bold]{escape(slug)}[/bold] — "
             + (f"{n_commits} new commit(s) since {as_of}" if as_of
                else f"no profile yet, first pass ({n_commits} commit(s) of history)")
             + " → running…")
        started = time.monotonic()
        clerk_push("processing", client=slug, phase="reading",
                   message=f"reading documents{' since ' + as_of if as_of else ''}")
        try:
            uri, key = resolve_model(ref)
            body = await _run_pass(root, slug, name, as_of, changes, uri, key,
                                   resolve_model=resolve_model)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 — one bad case must not end the sweep
            # The watermark stays put, so this case is retried next tick.
            _log(f"  [red]{escape(slug)} — pass failed after "
                 f"{time.monotonic() - started:.0f}s: "
                 f"{type(exc).__name__}: {escape(str(exc))}[/red]")
            clerk_push("error", client=slug, message=f"{type(exc).__name__}")
            continue
        if not body.startswith("## Needs attention"):
            # No document in there at all — a refusal, an apology, an error
            # relayed as prose. Writing it would replace a good profile with
            # text the assistant then goes on to trust. Leaving the watermark
            # alone means the next tick tries this case again.
            _log(f"  [red]{escape(slug)} — unusable response, skipped: "
                 f"{escape(body[:160])!r}[/red]")
            continue
        try:
            profile_path.parent.mkdir(parents=True, exist_ok=True)
            profile_path.write_text(_header(name, head) + body.rstrip() + "\n",
                                    encoding="utf-8")
        except OSError as exc:
            _log(f"  [red]{escape(slug)} — write failed: {escape(str(exc))}[/red]")
            continue
        _log(f"  [green]{escape(slug)} — profile.ai updated → as of {head} "
             f"({time.monotonic() - started:.0f}s)[/green]")
        clerk_push("done", client=slug, message="profile.ai updated")
        done += 1
    return done


def _any_client_stale(root: Path, head: str) -> bool:
    """True if any active case's watermark lags HEAD and has real changes.

    The cheap probe that decides whether to arm the settle window — git-only,
    zero tokens.  Mirrors the skip logic in ``tick`` so the two never disagree
    about whether there is work to do.
    """
    for slug, _ in _active_clients(root):
        as_of = _watermark(root / "cases" / slug / PROFILE_REL)
        if as_of == head:
            continue
        changes = _pending(root, slug, as_of)
        if changes.strip():
            return True
    return False


async def run_forever(resolve_model: Callable[[str], tuple[str, str]],
                      idle_poll_secs: int = IDLE_POLL_SECS,
                      settle_secs: int = SETTLE_SECS) -> None:
    """Adaptive poll-and-settle loop — the only scheduler clerk has.

    Two phases:

    * **Idle** — wake every ``idle_poll_secs`` and check whether any case's
      watermark lags HEAD (git-only, zero tokens).  Nothing to do → back to
      sleep, so a short poll costs nothing.

    * **Settle** — the moment work is detected, arm a ``settle_secs`` cooldown
      that lets a burst of saves fold into one pass.  New commits during the
      window reset the timer, so a lawyer who keeps editing never triggers a
      mid-session pass.  When the window expires, run one full sweep and
      return to idle.
    """
    _log(f"🖋️ started — first sweep in {FIRST_SWEEP_DELAY_SECS}s, "
         f"poll every {idle_poll_secs}s, settle {settle_secs}s")
    await asyncio.sleep(FIRST_SWEEP_DELAY_SECS)

    settle_until: float | None = None   # None = idle; a monotonic deadline = settling
    settle_head: str | None = None      # HEAD captured when settle began

    while True:
        if settle_until is None:
            await asyncio.sleep(idle_poll_secs)
        else:
            # Inside the settle window: sleep just long enough to hit the
            # deadline, capped by the poll interval so a reset lands on time.
            remaining = settle_until - time.monotonic()
            if remaining > 0:
                await asyncio.sleep(min(remaining, idle_poll_secs))

        # ── Probe (cheap, 0 tokens) ──
        try:
            root = local_repo_path()
        except RepoError:
            continue
        if not (root / "cases").is_dir():
            continue
        head = _head(root)
        if not head:
            continue

        if settle_until is None:
            # Idle: is anyone stale?
            if _any_client_stale(root, head):
                settle_until = time.monotonic() + settle_secs
                settle_head = head
                _log(f"changes detected at [cyan]{head}[/cyan] — "
                     f"settling for {settle_secs}s")
                clerk_push("scanning", message=f"changes detected, settling {settle_secs}s")
        elif time.monotonic() >= settle_until:
            # Settle window expired — run the pass now.
            started = time.monotonic()
            try:
                n = await tick(resolve_model)
                _log(f"sweep done in {time.monotonic() - started:.0f}s — "
                     + (f"[green]{n} case(s) rewritten[/green]" if n
                        else "nothing to do")
                     + f", next poll in {idle_poll_secs}s")
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 — the loop outlives any single failure
                _log(f"[red]sweep failed: {type(exc).__name__}: "
                     f"{escape(str(exc))}[/red]")
            settle_until = None
            settle_head = None
            clerk_push("idle", message="up to date")
        elif head != settle_head:
            # New commits landed during the settle window — the lawyer is still
            # working, so push the deadline out for another full window.
            settle_until = time.monotonic() + settle_secs
            settle_head = head
            _log(f"new commits during settle — extending by {settle_secs}s")


if __name__ == "__main__":
    # One sweep now:  uv run python -m agents.clerk [slug]
    # The prompt is what needs iterating, and neither waiting out a tick nor
    # rewriting every case to inspect one makes that bearable.
    #
    # Direct mode:   uv run python -m agents.clerk --direct <slug>
    # Bypasses git/watermark entirely — hands _run_pass an empty change set so
    # clerk reads everything from disk. Prints the document to stdout and also
    # writes it to the case's ai/profile.ai, so you see the real result.

    import yaml as _yaml

    args = sys.argv[1:]
    _direct = "--direct" in args
    if _direct:
        args.remove("--direct")
    _only = args[0] if args else None

    from agent_service import resolve_model  # local: avoids an import cycle

    if _direct and _only:
        # Direct mode: skip tick(), call _run_pass with empty changes.
        root = local_repo_path()
        client_dir = root / "cases" / _only
        if not client_dir.is_dir():
            print(f"[clerk] no such case: {_only}")
            sys.exit(1)
        meta = _yaml.safe_load(
            (client_dir / "case.yaml").read_text(encoding="utf-8")) or {}
        name = str(meta.get("name") or _only)

        ref = _default_ref()
        if not ref:
            print("[clerk] no model configured")
            sys.exit(1)
        uri, key = resolve_model(ref)

        # Empty changes → _turn() says "nothing in the log — work from what is
        # on disk", which is exactly what we want: clerk reads everything.
        changes = ""
        print(f"[clerk] direct pass on {_only} ({name}) with {ref}…")
        started = time.monotonic()
        body = asyncio.run(_run_pass(root, _only, name, None, changes, uri, key,
                                     resolve_model=resolve_model))
        elapsed = time.monotonic() - started

        if not body.startswith("## Needs attention"):
            print(f"[clerk] unusable response ({elapsed:.0f}s):")
            print(body[:500])
            sys.exit(1)

        # Write to the case's ai/profile.ai (same as tick does).
        head = _head(root) or "direct"
        profile_path = client_dir / PROFILE_REL
        profile_path.parent.mkdir(parents=True, exist_ok=True)
        profile_path.write_text(_header(name, head) + body.rstrip() + "\n",
                                encoding="utf-8")
        print(f"[clerk] profile.ai written ({elapsed:.0f}s, as of {head})")
        print(f"[clerk] {profile_path}")
    else:
        print(f"[clerk] {asyncio.run(tick(resolve_model, only=_only))} case(s) rewritten")
