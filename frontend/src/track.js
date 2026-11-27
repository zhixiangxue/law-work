/* UI telemetry — the frontend's only analytics path. Fire-and-forget: every
   event rides the `track_ui` bridge into the same Python logging track
   channel the backend uses (the backend adds the `ui.` prefix if missing).
   Silent on every failure — a tracking call must never break a click, and
   plain-browser demo mode (no pywebview) simply sends nothing.

   Discipline mirrors log.py: actions only, never content — no filenames,
   paths, document text, or anything the user typed. Allowed payload keys:
   enum-ish labels (view names, panel ids, file extensions) and counts. */
export function track(event, payload) {
  try {
    const api = window.pywebview && window.pywebview.api;
    if (!api || typeof api.track_ui !== "function") return;
    Promise.resolve(api.track_ui(event, payload || null)).catch(() => {});
  } catch (e) { /* telemetry never throws into the UI */ }
}

/* Open a web page in the OS browser — used by the login agreement line and
   the Settings privacy links. Falls back to window.open for demo mode. */
export function openWebPage(url) {
  try {
    const api = window.pywebview && window.pywebview.api;
    if (api && typeof api.open_url === "function") {
      Promise.resolve(api.open_url(url)).catch(() => {});
      return;
    }
  } catch (e) { /* fall through */ }
  window.open(url, "_blank", "noopener");
}

export const SITE_URL = "https://xuezhixiang.com";
export const TERMS_URL = `${SITE_URL}/terms.html`;
export const PRIVACY_URL = `${SITE_URL}/privacy.html`;
