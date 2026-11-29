/* Shared helpers: tree ops, slugs, composer pill insertion */

/* ================= Chinese display labels =================
   The backend contract stays English (case.yaml keys and snapshot labels) —
   the UI maps them to Chinese here so data values never change. */
export const CASE_TYPE_ZH = {
  Contract: "合同", Labor: "劳动", Family: "家事", Debt: "债务", Tort: "侵权",
  Property: "房产", Corporate: "公司", Criminal: "刑事", Other: "其他",
};
export const PARTY_KIND_ZH = { Individual: "个人", Company: "公司" };
export const STAGE_ZH = {
  consultation: "咨询中", retained: "已委托", filed: "已立案",
  hearing: "庭审中", closed: "已结案", dismissed: "已驳回",
};
export function zhCaseType(t) { return CASE_TYPE_ZH[t] || t || "—"; }
export function zhPartyKind(k) { return PARTY_KIND_ZH[k] || k || "—"; }
/* Stage labels arrive as English strings from the backend; the stage key is
   the stable identity, and terminal stages carry a date suffix ("Closed
   06/30") that survives into the Chinese label. */
export function zhStageLbl(c) {
  if (!c) return "";
  const s = STAGE_ZH[c.stage];
  if (!s) return c.stageLbl || "";
  const m = (c.stageLbl || "").match(/(\d{2}\/\d{2})$/);
  return m ? `${s} ${m[1]}` : s;
}


export function slugify(n) { return n.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }

/* File-type badge for pills — the same vocabulary the tree and tabs speak
   (.fbadge), extended with the office family so Word/Excel/PowerPoint get
   their colors too. Returns [class, label]; null when the name has no
   extension to badge. */
const PILL_BADGE = {
  pdf: ["pdf", "PDF"],
  md: ["md", "MD"], txt: ["txt", "TXT"], yml: ["yml", "YML"], yaml: ["yml", "YML"],
  eml: ["eml", "EML"], ai: ["ai", "AI"],
  png: ["img", "IMG"], jpg: ["img", "IMG"], jpeg: ["img", "IMG"],
  gif: ["img", "IMG"], webp: ["img", "IMG"], bmp: ["img", "IMG"],
  doc: ["doc", "DOC"], docx: ["doc", "DOC"],
  xls: ["xls", "XLS"], xlsx: ["xls", "XLS"], csv: ["xls", "CSV"],
  ppt: ["ppt", "PPT"], pptx: ["ppt", "PPT"],
};
export function pillBadge(name) {
  const n = String(name || "");
  const dot = n.lastIndexOf(".");
  if (dot <= 0 || dot === n.length - 1) return null;   // no usable extension
  const ext = n.slice(dot + 1).toLowerCase();
  return PILL_BADGE[ext] || ["", ext.length <= 4 ? ext.toUpperCase() : ext.slice(0, 3).toUpperCase()];
}

/* Locate the children array of a dir path ("" = tree root) */
function findChildren(arr, path) {
  if (!path) return arr;
  let cur = arr;
  for (const part of path.split("/")) {
    const n = cur.find(x => x.name === part && x.type === "dir");
    if (!n) return null;
    n.children = n.children || [];
    cur = n.children;
  }
  return cur;
}

/* Locate a single node by its full path */
export function findNode(arr, path) {
  if (!path) return null;
  const parts = path.split("/");
  const name = parts.pop();
  const children = findChildren(arr, parts.join("/"));
  return children ? children.find(x => x.name === name) || null : null;
}

/* Citation links (mai://<doc>/<page>) only resolve inside the app — flatten
   them to a readable page marker so the exported markdown stands alone. */
function stripCitationLinks(s) {
  return String(s)
    .replace(/\[([^\]]*)\]\(mai:\/\/[^/\s)]+\/(\d+)\)/g, (m, t, p) => (t ? `${t} (P.${p})` : `P.${p}`))
    .replace(/mai:\/\/[^/\s)]+\/(\d+)/g, "P.$1");
}

/* One conversation → clean markdown transcript: bold role labels over each
   block, tool-call plumbing and recalled messages dropped, attachments and
   quotes kept so the exported text matches what was actually asked. */
export function buildConvMarkdown(title, messages) {
  const lines = [`# ${title || "Conversation"}`, "",
                 `> Exported ${new Date().toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })} · Law Work`, ""];
  for (const m of messages || []) {
    if (m._recalled) continue;
    if (m.role === "assistant" && m.tool_calls && m.tool_calls.length) continue;
    if (m.role === "user") {
      const d = m.custom && m.custom.display;
      const text = String((d ? d.text : m.content) || "").trim();
      const names = (d && d.pills ? d.pills : m.pills || []).map(p =>
        p && p.name ? p.name : String((p && p.path) || "").split("/").pop()).filter(Boolean);
      lines.push("**user:**", "");
      if (text) lines.push(text, "");
      if (names.length) lines.push(`Attachments: ${names.join(", ")}`, "");
      for (const q of (d && d.quotes) || []) {
        const src = q && q.path ? String(q.path).split("/").pop() : "";
        lines.push(`> ${String(q.text || "").replace(/\n/g, "\n> ")}${src ? ` — ${src}` : ""}`, "");
      }
    } else if (m.role === "assistant") {
      const body = String(stripCitationLinks(m.content) || "").trim();
      if (!body) continue;
      lines.push("**assistant:**", "", body, "");
    }
  }
  return lines.join("\n");
}

/* Small SVG icons for composer pills */
export const SVG_FILE = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg>`;
export const SVG_FOLDER = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>`;
export const SVG_QUOTE = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21c3-2 5-5 5-9H4V4h8v8c0 5-3 8-9 9z"/><path d="M15 21c3-2 5-5 5-9h-4V4h8v8c0 5-3 8-9 9z" transform="translate(-2 0) scale(.92)"/></svg>`;

const escapeHtml = s =>
  s.replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

/* Drop a ready-made pill at the caret of #chat-input; typing continues
   around it. DOM-based on purpose — the composer is a contenteditable. */
function placePillAtCaret(pill) {
  const input = document.getElementById("chat-input");
  if (!input) return;
  input.focus();
  const sel = window.getSelection();
  let range = sel.rangeCount ? sel.getRangeAt(0) : null;
  if (!range || !input.contains(range.commonAncestorContainer)) {
    range = document.createRange();
    range.selectNodeContents(input);
    range.collapse(false);
  }
  range.insertNode(pill);
  // Trailing space so the caret lands after the pill, ready for more text
  const space = document.createTextNode("\u00A0");
  pill.after(space);
  range.setStartAfter(space);
  range.collapse(true);
  sel.removeAllRanges();
  sel.addRange(range);
}

/* Canonical file identity on a pill — the same (scope, tree-path) pair the
   read_file bridge speaks. The label stays a basename for the human; the
   dataset is what the send pipeline serializes so the agent knows exactly
   which file this is, not just what it's called. */
function tagAddress(pill, addr) {
  if (!addr || !addr.scope) return;
  pill.dataset.scope = addr.scope;
  pill.dataset.path = addr.path || "";
}

export function insertPill(name, isDir, addr, thumbUrl) {
  const pill = document.createElement("span");
  pill.className = "pill";
  pill.contentEditable = "false";
  // Echoed into the sent bubble as a chip — the label and folder-ness must
  // survive serialization, not be re-derived from the path
  pill.dataset.name = name;
  if (isDir) pill.dataset.dir = "1";
  tagAddress(pill, addr);
  if (addr && addr.scope) pill.title = addr.scope + "/" + (addr.path || "");
  // Icon slot: pasted screenshots show a real thumbnail (the blob lives as
  // long as the pill — the hover preview reuses the URL — and is revoked on
  // dismiss: ✕ here, the send path clears the composer and revokes there);
  // other files get the colored type badge the tree and tabs already speak,
  // folders keep their glyph.
  const badge = isDir ? null : pillBadge(name);
  const icon = thumbUrl
    ? `<img class="thumb" src="${thumbUrl}">`
    : isDir ? SVG_FOLDER
    : badge ? `<span class="fbadge pbadge ${badge[0]}">${badge[1]}</span>`
    : SVG_FILE;
  pill.innerHTML = `${icon}${escapeHtml(name)}<span class="x">✕</span>`;
  placePillAtCaret(pill);
}

/* Selected document text → quote pill. The label is a short glimpse (CSS
   clamps it with an ellipsis) plus a dim source-file tag, so you can see the
   provenance rides along — not just the words. The full passage and path go
   in the hover title; the machine identity in data-scope/data-path. */
export function insertQuotePill(text, addr) {
  const pill = document.createElement("span");
  pill.className = "pill quote";
  pill.contentEditable = "false";
  const from = addr && addr.scope ? addr.scope + "/" + (addr.path || "") : "";
  pill.title = from ? `${from}\n\u201C${text}\u201D` : text;
  pill.dataset.quote = text;
  tagAddress(pill, addr);
  // Hard cap keeps huge selections out of the DOM; CSS does the visual trim
  const label = text.length > 80 ? text.slice(0, 80).trimEnd() + "…" : text;
  const srcName = addr && addr.path ? addr.path.split("/").pop() : "";
  pill.innerHTML = `${SVG_QUOTE}<span class="q">${escapeHtml(label)}</span>`
    + (srcName ? `<span class="src">${escapeHtml(srcName)}</span>` : "")
    + `<span class="x">✕</span>`;
  placePillAtCaret(pill);
}

/* Hover a pill thumbnail → a floating preview big enough to actually read.
   A CSS-only popover gets clipped by the scroll containers pills live in
   (composer, chat thread), so one shared fixed-position viewer mounts on
   <body> and positions itself against the hovered pill. Works for both the
   composer pill (live blob URL) and the echoed chip (repo read-back). */
let pvEl = null;
function showPillPreview(img) {
  if (!pvEl) {
    pvEl = document.createElement("div");
    pvEl.id = "pill-preview";
    pvEl.innerHTML = "<img>";
    document.body.appendChild(pvEl);
  }
  const pic = pvEl.firstChild;
  if (pvEl.style.display === "block" && pic.src === img.src) return;
  pic.src = img.src;
  pvEl.style.display = "block";
  const r = img.getBoundingClientRect();
  const pw = pvEl.offsetWidth, ph = pvEl.offsetHeight;
  const x = Math.max(8, Math.min(r.left + r.width / 2 - pw / 2, window.innerWidth - pw - 8));
  let y = r.top - ph - 8;   // prefer above — both chat surfaces sit low in the window
  if (y < 8) y = Math.min(r.bottom + 8, Math.max(8, window.innerHeight - ph - 8));
  pvEl.style.left = x + "px";
  pvEl.style.top = y + "px";
}
function hidePillPreview() { if (pvEl) pvEl.style.display = "none"; }
if (!window.__pillPreviewHooked) {
  window.__pillPreviewHooked = true;
  document.addEventListener("mouseover", e => {
    const img = e.target.closest?.(".pill .thumb");
    if (img) showPillPreview(img);
  });
  document.addEventListener("mouseout", e => {
    if (e.target.closest?.(".pill .thumb")) hidePillPreview();
  });
}

/* Dismiss a composer pill via its ✕. Delegated on purpose: an inline
   onclick baked into innerHTML is unreliable inside the contenteditable
   composer (image pills stopped responding), and one listener covers every
   pill — past, present, and quote. Thumbnail blobs are revoked here, the
   only place their lifetime ends besides the send path. */
if (!window.__pillDismissHooked) {
  window.__pillDismissHooked = true;
  document.addEventListener("click", e => {
    const x = e.target.closest?.(".pill > .x");
    if (!x) return;
    const pill = x.parentElement;
    pill.querySelectorAll("img").forEach(i => {
      if (i.src.startsWith("blob:")) URL.revokeObjectURL(i.src);
    });
    pill.remove();
  });
}
