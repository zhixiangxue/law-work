<script setup>
/* CaseGraph — live interactive renderer over cases/<id>/analysis/case-graph.json.

   The graph JSON is the single source of truth (schema v1, produced by the
   case-analysis skill via the analyze_case tool). This component renders it
   with AntV G6: a deterministic layered layout (parties | event timeline |
   evidence | claims | issues as left-to-right columns), drag / zoom /
   hover-highlight interactions, a click detail panel and verdict filters.
   Nothing is persisted here — every rebuild re-renders the JSON as-is.

   The layout and edge-routing logic mirrors the skill's reference renderer
   (law-skills case-analysis/examples/render_graph.py) so the two views of a
   graph stay visually consistent. */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import G6 from "@antv/g6";
import { store } from "../store.js";

const props = defineProps({
  graph: { type: Object, default: null },
  scope: { type: String, default: "" },   // case folder name — bridge calls
  path: { type: String, default: "" },    // scope-relative file path
});

const containerEl = ref(null);
const selected = ref(null);   // { type: "node" | "edge", id } — detail panel
const filterMode = ref("all"); // all | ok | bad | warn

/* ── labels / palettes ── */
const KIND_LABELS = { party: "当事人", event: "事件", evidence: "证据", claim: "诉请", issue: "争议焦点" };
const VERDICT_LABELS = { "in-time": "在时效内", "expired": "已过时效", "borderline": "临界" };
const VERDICT_CLASS = { "in-time": "ok", "expired": "bad", "borderline": "warn" };
const ROLE_LABELS = { plaintiff: "原告", defendant: "被告", third: "第三人" };
const KIND2_LABELS = { individual: "个人", company: "公司", organization: "组织" };
const EVIDENCE_FORM_LABELS = { document: "书证", electronic: "电子数据", witness: "证人证言", physical: "物证", audio_video: "视听资料" };
const INTERRUPTION_LABELS = { suit: "起诉/仲裁", demand: "主张权利", agreement: "同意履行" };
const EDGE_KIND_LABELS = { relation: "关系", chain: "时间线", participate: "参与", proves: "证明", involves: "涉及", party: "请求", against: "相对", links: "关联" };

/* Canvas colors follow the app theme (G6 paints on canvas, so CSS variables
   cannot reach it — two palettes, picked on rebuild). */
const PALETTES = {
  dark: {
    canvasBg: "#121211", nodeFill: "#1a1a1a", issueFill: "#2b2110",
    text: "#b8b8b8", ok: "#3cd742", bad: "#eb361c", warn: "#d0a53c",
    brand: "#6ba3d0", defendant: "#2dd4bf", dark: "#7a7a7a", line: "#333333",
    // Claim nodes: blue-grey border = node kind, tinted fill = verdict.
    claim: "#7d8db1",
    okFill: "#142918", badFill: "#331410", warnFill: "#2f2410",
  },
  light: {
    canvasBg: "#fcfcfb", nodeFill: "#ffffff", issueFill: "#fff4e5",
    text: "#38382f", ok: "#1f9d24", bad: "#c62828", warn: "#8a6a12",
    brand: "#2f81f7", defendant: "#0d9488", dark: "#8a8a8a", line: "#c3c3bc",
    claim: "#5b6b8c",
    okFill: "#e6f4ea", badFill: "#fdecea", warnFill: "#fff4e5",
  },
};
const isLight = computed(() => store.theme === "light");
const pal = computed(() => PALETTES[isLight.value ? "light" : "dark"]);

/* ── graph model (flattened nodes/edges, mirrored from the skill's
      reference renderer so the JS here stays a dumb renderer) ── */
function buildModel(src) {
  const verdicts = Object.fromEntries((src.limitation || []).map(l => [l.claim, l]));
  const fees = Object.fromEntries((src.fees || []).map(f => [f.claim, f]));
  const partiesById = Object.fromEntries((src.parties || []).map(p => [p.id, p]));
  const events = [...(src.events || [])].sort((a, b) => String(a.date).localeCompare(String(b.date)));

  const partyEvents = {}, partyClaims = {}, claimEvidence = {}, claimIssues = {};
  (src.parties || []).forEach(p => { partyEvents[p.id] = []; partyClaims[p.id] = []; });
  (src.claims || []).forEach(c => { claimEvidence[c.id] = []; claimIssues[c.id] = []; });
  events.forEach(e => (e.parties || []).forEach(pid => { if (partyEvents[pid]) partyEvents[pid].push(e.id); }));
  (src.claims || []).forEach(c => {
    if (partyClaims[c.party]) partyClaims[c.party].push(c.id);
    if (partyClaims[c.against]) partyClaims[c.against].push(c.id);
  });
  (src.evidence || []).forEach(v => (v.proves || []).forEach(cid => { if (claimEvidence[cid]) claimEvidence[cid].push(v.id); }));
  (src.issues || []).forEach(i => (i.claims || []).forEach(cid => { if (claimIssues[cid]) claimIssues[cid].push(i.id); }));

  const nodes = [], edges = [];
  (src.parties || []).forEach(p => nodes.push({
    id: p.id, kind: "party", label: p.name || p.id, role: p.role, kind2: p.kind, note: p.note,
    events: partyEvents[p.id] || [], claims: partyClaims[p.id] || [],
  }));
  (src.claims || []).forEach(c => {
    const v = verdicts[c.id] || {}, f = fees[c.id] || {};
    nodes.push({
      id: c.id, kind: "claim", label: c.description || c.id, amount: c.amount,
      legal_basis: c.legal_basis, party: c.party, against: c.against,
      verdict: v.verdict, basis: v.basis, start: v.start, expiry: v.expiry,
      interruptions: v.interruptions || [], fee: f.fee, fee_breakdown: f.breakdown, halved: f.halved,
      evidence: claimEvidence[c.id] || [], issues: claimIssues[c.id] || [],
    });
  });
  events.forEach(e => nodes.push({
    id: e.id, kind: "event", label: e.title || e.id, date: e.date, title: e.title,
    description: e.description, parties: e.parties || [], evidence: e.evidence || [],
  }));
  (src.evidence || []).forEach(v => nodes.push({
    id: v.id, kind: "evidence", label: v.name || v.id, form: v.form, path: v.path,
    note: v.note, proves: v.proves || [],
  }));
  (src.issues || []).forEach(i => nodes.push({
    id: i.id, kind: "issue", label: i.title || "（未命名焦点）", title: i.title,
    summary: i.summary, claims: i.claims || [],
  }));

  (src.relations || []).forEach(r => edges.push({
    source: r.from, target: r.to, kind: "relation",
    label: r.type, description: r.description, start: r.start, end: r.end,
  }));
  events.forEach((e, i) => { if (events[i + 1]) edges.push({ source: e.id, target: events[i + 1].id, kind: "chain" }); });
  events.forEach(e => {
    (e.parties || []).forEach(pid => { if (partiesById[pid]) edges.push({ source: pid, target: e.id, kind: "participate" }); });
    (e.evidence || []).forEach(vid => edges.push({ source: e.id, target: vid, kind: "links" }));
  });
  (src.evidence || []).forEach(v => (v.proves || []).forEach(cid => edges.push({ source: v.id, target: cid, kind: "proves" })));
  (src.claims || []).forEach(c => {
    if (partiesById[c.party]) edges.push({ source: c.id, target: c.party, kind: "party" });
    if (partiesById[c.against]) edges.push({ source: c.id, target: c.against, kind: "against" });
  });
  (src.issues || []).forEach(i => (i.claims || []).forEach(cid => edges.push({ source: i.id, target: cid, kind: "involves" })));
  return { nodes, edges };
}

/* ── deterministic layered layout (no simulation, never drifts) ──
   Columns: parties (left, stacked) | event timeline | evidence | claims
   | issues. Cross-links stay short; only party/against edges span several
   columns and ride the top/bottom corridors. */
const LAY = { H: 0, pos: {}, size: {}, claimIndex: {} };
function layoutLayered(nodes) {
  const eventsN = nodes.filter(n => n.kind === "event");
  const claimsN = nodes.filter(n => n.kind === "claim");
  const evdsN = nodes.filter(n => n.kind === "evidence");
  const issuesN = nodes.filter(n => n.kind === "issue");
  const partiesN = nodes.filter(n => n.kind === "party");
  const CX = 480;
  const H = Math.max(690, 90 + eventsN.length * 96 + 100);
  LAY.H = H;
  const seed = {};
  partiesN.forEach(n => {
    seed[n.id] = [140, n.role === "plaintiff" ? H * 0.42 : (n.role === "defendant" ? H * 0.75 : H * 0.9)];
  });
  eventsN.forEach((n, i) => { seed[n.id] = [CX, 80 + i * 96]; });
  claimsN.forEach((n, i) => { seed[n.id] = [900, 90 + i * 96]; });
  const claimSeedY = {};
  claimsN.forEach(n => { claimSeedY[n.id] = seed[n.id][1]; });
  const baseY = (n, key) => {
    const ys = (n[key] || []).map(id => claimSeedY[id]).filter(v => v != null);
    return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : 70;
  };
  // Greedy stacking: nearest free slot to the target band, so rows never
  // overlap even when several target the same claim.
  const stack = (arr, step, x, key) => {
    arr.sort((a, b) => baseY(a, key) - baseY(b, key));
    const taken = [];
    arr.forEach(n => {
      let y = baseY(n, key);
      for (let k = 0; k < 80; k++) {
        let clash = false;
        for (const t of taken) { if (Math.abs(t - y) < step) { clash = true; break; } }
        if (!clash) break;
        y += step;
      }
      taken.push(y);
      seed[n.id] = [x, y];
    });
  };
  stack(evdsN, 34, 690, "proves");
  stack(issuesN, 46, 1150, "claims");
  nodes.forEach(n => { LAY.pos[n.id] = seed[n.id]; });
  claimsN.forEach((n, i) => { LAY.claimIndex[n.id] = i; });
}

/* ── G6 visual models ── */
const textW = (s, px) => String(s || "").length * px;
const short = (s, n) => { s = String(s || ""); return s.length > n ? s.slice(0, n) + "…" : s; };
const money = v => (v == null ? "—" : "¥" + Number(v).toLocaleString("en-US"));
const arrow = (fill, w) => ({ path: G6.Arrow.triangle(w || 7, (w || 7) * 1.3, 0), fill });

function nodeModel(n, C) {
  const m = { id: n.id, kind: n.kind, data: n };
  m.x = LAY.pos[n.id][0];
  m.y = LAY.pos[n.id][1];
  if (n.kind === "party") {
    m.size = [Math.max(96, textW(short(n.label, 20), 13.5) + 44), 46];
    m.style = {
      // Defendant is purple, not red — red is reserved for the expired-
      // verdict semantics on claims.
      stroke: n.role === "plaintiff" ? C.brand : (n.role === "defendant" ? C.defendant : C.warn),
      fill: C.nodeFill, lineWidth: 2, radius: 10,
    };
    m.label = short(n.label, 20) + "\n" + (ROLE_LABELS[n.role] || "");
  } else if (n.kind === "event") {
    m.size = [Math.max(140, textW(short(n.title || n.label, 16), 12) + 32, textW(String(n.date || ""), 8.6) + 32), 44];
    m.style = { stroke: C.line, fill: C.nodeFill, lineWidth: 1.5, radius: 8 };
    m.label = (n.date || "") + "\n" + short(n.title || n.label, 16);
  } else if (n.kind === "claim") {
    m.size = [Math.max(168, textW(short(n.label, 14), 12.5) + 46), 46];
    // Border = node kind (claim), tinted fill = verdict — the two colour
    // dimensions must not overlap (claims vs. in-time both used green).
    const vc = VERDICT_CLASS[n.verdict] || "ok";
    m.style = { stroke: C.claim, fill: C[vc + "Fill"], lineWidth: 2, radius: 10 };
    m.label = short(n.label, 14) + "\n" + money(n.amount);
  } else if (n.kind === "evidence") {
    m.size = [Math.max(88, textW(short(n.label, 14), 12) + 30), 30];
    m.style = { stroke: C.dark, fill: C.nodeFill, lineWidth: 1.5, lineDash: [3, 2], radius: 6 };
    m.label = short(n.label, 14);
  } else {
    m.size = [Math.max(150, textW(short(n.title || n.label, 16), 12) + 30), 34];
    m.style = { stroke: C.warn, fill: C.issueFill, lineWidth: 1.5, lineDash: [4, 3], radius: 8 };
    m.label = short(n.title || n.label, 16);
  }
  LAY.size[n.id] = m.size;
  return m;
}

function edgeModel(e, C) {
  const m = { source: e.source, target: e.target, kind: e.kind, data: e };
  const st = { lineWidth: 1.2 };
  if (e.kind === "chain") {
    // Vertical timeline connector: bottom of one event to the top of the
    // next (events stack in one column). Rect anchors: 0=left 1=right
    // 2=bottom 3=top.
    m.type = "line";
    m.sourceAnchor = 2;
    m.targetAnchor = 3;
    st.stroke = C.dark; st.lineWidth = 1.5; st.endArrow = arrow(C.dark, 6);
  } else if (e.kind === "relation") {
    // Quadratic curve beside the party column — one control point bends
    // the line left of the stacked parties.
    const rs = LAY.pos[e.source], rt = LAY.pos[e.target];
    m.type = "quadratic";
    m.controlPoints = [{ x: (rs[0] + rt[0]) / 2 - 40, y: (rs[1] + rt[1]) / 2 }];
    st.stroke = "#e8710a"; st.lineWidth = 1.6;
    if (e.label) m.label = e.label;
  } else if (e.kind === "proves") {
    st.stroke = C.ok; st.opacity = 0.8; st.endArrow = arrow(C.ok, 7);
  } else if (e.kind === "involves") {
    st.stroke = C.warn; st.opacity = 0.9; st.endArrow = arrow(C.warn, 7);
  } else if (e.kind === "party" || e.kind === "against") {
    // Corridor route as explicit polyline control points: party edges ride
    // the top corridor, against edges the bottom one, staggered by claim
    // index. Endpoints stay live — G6 re-anchors them on every redraw.
    const ps = LAY.pos[e.source], pt = LAY.pos[e.target];
    const ci = LAY.claimIndex[e.source] || 0;
    const sx = ps[0] - LAY.size[e.source][0] / 2 - ci * 3;
    const ex = pt[0] + LAY.size[e.target][0] / 2;
    const corr = e.kind === "party" ? 10 - ci * 5 : LAY.H + 34 + ci * 5;
    m.type = "polyline";
    m.controlPoints = [{ x: sx, y: ps[1] }, { x: sx, y: corr }, { x: ex, y: corr }];
    if (e.kind === "party") {
      st.stroke = C.brand; st.endArrow = arrow(C.brand, 7);
    } else {
      st.stroke = C.defendant; st.lineDash = [5, 3]; st.endArrow = arrow(C.defendant, 7);
    }
  } else if (e.kind === "participate") {
    st.stroke = C.dark; st.opacity = 0.45; st.endArrow = arrow(C.dark, 6);
  } else if (e.kind === "links") {
    st.stroke = C.dark; st.opacity = 0.6; st.endArrow = arrow(C.dark, 6);
  } else {
    st.stroke = C.dark; st.lineWidth = 2;
  }
  m.style = st;
  return m;
}

/* ── G6 lifecycle ── */
let graph = null;
let model = null;          // { nodes, edges } flattened graph
const nodeById = id => model.nodes.find(n => n.id === id);
const edgeById = id => model.edges.find(e => `${e.source}->${e.target}->${e.kind}` === id);

function nodeName(id) {
  const n = nodeById(id);
  return n ? n.label : id;
}

function neighSets(id) {
  const ns = new Set([id]), es = new Set();
  graph.getEdges().forEach(e => {
    const s = e.getSource().getModel().id, t = e.getTarget().getModel().id;
    if (s === id || t === id) { es.add(e); ns.add(s); ns.add(t); }
  });
  return { nodes: ns, edges: es };
}
function clearHov() {
  graph.getNodes().forEach(it => it.clearStates("hov"));
  graph.getEdges().forEach(e => e.clearStates("hov"));
}
function applyHi(s) {
  clearHov();
  graph.getNodes().forEach(it => it.setState("hov", !s.nodes.has(it.getModel().id)));
  graph.getEdges().forEach(e => e.setState("hov", !s.edges.has(e)));
}
let sticky = null;
function setSticky(s) { sticky = s; applyHi(s); }
function clearSticky() { sticky = null; clearHov(); }

function selectNode(id) {
  const n = nodeById(id);
  if (!n) return;
  selected.value = { type: "node", id };
  setSticky(neighSets(id));
}
function selectEdge(edgeId) {
  const e = edgeById(edgeId);
  if (!e) return;
  selected.value = { type: "edge", id: edgeId };
  clearSticky();
}
function clearSel() { selected.value = null; clearSticky(); }

/* Verdict filter: dim every node/edge not attached to a matching claim. */
function applyFilter() {
  const dimSet = new Set();
  if (filterMode.value !== "all") {
    const target = { ok: "in-time", bad: "expired", warn: "borderline" }[filterMode.value];
    const keep = new Set();
    graph.getNodes().forEach(it => {
      const m = it.getModel();
      if (m.kind === "claim" && m.data.verdict === target) keep.add(m.id);
    });
    graph.getNodes().forEach(it => {
      const m = it.getModel();
      let ok = m.kind === "claim" && keep.has(m.id);
      if (!ok) {
        for (const e of it.getEdges()) {
          const o = e.getSource() === it ? e.getTarget() : e.getSource();
          if (o.getModel().kind === "claim" && keep.has(o.getModel().id)) { ok = true; break; }
        }
      }
      if (!ok) dimSet.add(m.id);
    });
  }
  graph.getNodes().forEach(it => it.setState("dim", dimSet.has(it.getModel().id)));
  graph.getEdges().forEach(e => {
    const s = e.getSource().getModel().id, t = e.getTarget().getModel().id;
    e.setState("dim", dimSet.has(s) || dimSet.has(t));
  });
}

function rebuild() {
  if (graph) { graph.destroy(); graph = null; }
  selected.value = null;
  if (!props.graph || !props.graph.parties || !props.graph.parties.length) return;
  const C = pal.value;
  model = buildModel(props.graph);
  layoutLayered(model.nodes);
  const el = containerEl.value;
  const width = el.clientWidth || 800;
  const height = el.clientHeight || 560;
  graph = new G6.Graph({
    container: el,
    width, height,
    fitView: true,
    fitViewPadding: 36,
    layout: { type: "preset" },  // positions come from layoutLayered
    modes: { default: ["drag-canvas", "zoom-canvas", "drag-node"] },
    defaultNode: {
      type: "rect",
      labelCfg: { position: "center", style: { fill: C.text, fontFamily: '-apple-system, "PingFang SC", "Microsoft YaHei", sans-serif', fontSize: 12 } },
    },
    defaultEdge: { type: "line" },
    nodeStateStyles: { dim: { opacity: 0.1 }, hov: { opacity: 0.15 } },
    edgeStateStyles: { dim: { opacity: 0.1 }, hov: { opacity: 0.15 } },
  });
  graph.data({
    nodes: model.nodes.map(n => nodeModel(n, C)),
    edges: model.edges.map(e => edgeModel(e, C)),
  });
  graph.render();

  graph.on("node:mouseenter", ev => { if (!sticky) applyHi(neighSets(ev.item.getModel().id)); });
  graph.on("node:mouseleave", () => { if (!sticky) clearHov(); });
  graph.on("node:click", ev => selectNode(ev.item.getModel().id));
  graph.on("edge:click", ev => {
    const m = ev.item.getModel();
    selectEdge(`${m.source}->${m.target}->${m.kind}`);
  });
  graph.on("canvas:click", () => clearSel());
  applyFilter();
}

const onResize = () => {
  if (!graph || !containerEl.value) return;
  graph.changeSize(containerEl.value.clientWidth, containerEl.value.clientHeight);
  graph.fitView(36);
};
/* Double-click re-fits the viewport (positions are static). */
const onDblClick = () => {
  if (!graph) return;
  clearSel();
  graph.fitView(36);
};

onMounted(async () => {
  await nextTick();
  rebuild();
  window.addEventListener("resize", onResize);
  containerEl.value.addEventListener("dblclick", onDblClick);
});
onBeforeUnmount(() => {
  window.removeEventListener("resize", onResize);
  if (containerEl.value) containerEl.value.removeEventListener("dblclick", onDblClick);
  if (graph) { graph.destroy(); graph = null; }
});

/* File edits / theme flips re-render from the same JSON — the view is
   always a fresh drawing of the current file content. */
watch(() => props.graph, () => rebuild());
watch(isLight, () => rebuild());

/* ── detail panel data ── */
const selNode = computed(() => (selected.value?.type === "node" ? nodeById(selected.value.id) : null));
const selEdge = computed(() => (selected.value?.type === "edge" ? edgeById(selected.value.id) : null));

const claimName = id => { const c = nodeById(id); return c ? short(c.label, 14) : id; };
const totalFee = computed(() => (props.graph?.fees || []).reduce((n, f) => n + (f.fee || 0), 0));
const fmt = n => (n == null ? "—" : "¥ " + Number(n).toLocaleString("zh-CN"));

const FILTERS = [
  ["all", "全部"], ["ok", "在时效内"], ["bad", "已过时效"], ["warn", "临界"],
];
function setFilter(mode) { filterMode.value = mode; applyFilter(); }

function roleColor(role) {
  const C = pal.value;
  return role === "plaintiff" ? C.brand : role === "defendant" ? C.defendant : C.warn;
}

/* Render the same JSON to a self-contained HTML (host side) and open it in
   the OS browser — the lawyer's full-screen view of the graph. */
function openInBrowser() {
  if (!props.scope || !props.path) return;
  if (window.pywebview?.api?.open_case_graph) {
    window.pywebview.api.open_case_graph(props.scope, props.path);
  } else {
    console.warn("open_case_graph unavailable outside the desktop app");
  }
}

/* Legend swatches mirror the on-canvas colors (palette-driven, so the
   legend and the graph always agree, in both themes). */
const legend = computed(() => {
  const C = pal.value;
  const sw = style => ({ width: "11px", height: "11px", borderRadius: "3px",
                        display: "inline-block", border: "1px solid " + C.line,
                        background: C.nodeFill, ...style });
  return [
    { key: "p-plaintiff", label: "原告", style: sw({ border: "2px solid " + C.brand }) },
    { key: "p-defendant", label: "被告", style: sw({ border: "2px solid " + C.defendant }) },
    { key: "k-event", label: "事件", style: sw({}) },
    { key: "k-evidence", label: "证据", style: sw({ borderStyle: "dashed", borderColor: C.dark }) },
    { key: "k-claim", label: "诉请", style: sw({ border: "2px solid " + C.claim }) },
    { key: "k-issue", label: "争议焦点", style: sw({ borderStyle: "dashed", borderColor: C.warn, background: C.issueFill }) },
    { key: "v-ok", label: "时效内", style: sw({ background: C.okFill, borderColor: C.claim }) },
    { key: "v-bad", label: "已过时效", style: sw({ background: C.badFill, borderColor: C.claim }) },
    { key: "v-warn", label: "临界", style: sw({ background: C.warnFill, borderColor: C.claim }) },
  ];
});
</script>

<template>
  <div id="casegraph">
    <!-- Empty state: the file is open but the skill hasn't produced a graph -->
    <div v-if="!props.graph || !props.graph.parties || !props.graph.parties.length" class="cg-empty">
      <div class="cg-empty-ic">
        <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="9" r="2.5"/><circle cx="9" cy="18" r="2.5"/><path d="M8.3 7.2 15.7 8M7.5 8.3 9.6 15.8M15.7 11.3l-5 5"/></svg>
      </div>
      <div class="cg-empty-t">尚无案件图谱</div>
      <div class="cg-empty-m">在对话中让 AI"分析案情"——case-analysis 技能会梳理当事人、诉请与事实时间线，并把结果写入本文件。</div>
    </div>

    <template v-else>
      <div class="cg-head">
        <div class="cg-row1">
          <span class="cg-title">{{ props.graph.case }}</span>
          <span class="cg-total" v-if="totalFee">诉讼费合计 <b>{{ fmt(totalFee) }}</b></span>
          <button class="cg-browser" @click="openInBrowser">在浏览器中显示</button>
        </div>
        <div class="cg-row2">
          <div class="cg-filters">
            <button v-for="[mode, label] in FILTERS" :key="mode"
                    :class="{ on: filterMode === mode }" @click="setFilter(mode)">{{ label }}</button>
          </div>
          <div class="cg-legend">
            <span v-for="item in legend" :key="item.key" class="cg-lg">
              <i :style="item.style"></i>{{ item.label }}
            </span>
          </div>
        </div>
      </div>

      <div class="cg-main">
        <div ref="containerEl" class="cg-graph">
          <div class="cg-hint">滚轮缩放 · 拖拽节点/画布 · 点击查看详情 · 双击复位视图<br>由 case-analysis 生成 · 数据源 case-graph.json · 仅供办案参考，不构成法律意见</div>
        </div>

        <aside v-if="selected" class="cg-detail">
          <!-- node detail -->
          <div v-if="selNode" class="cg-d-head">
            <span class="cg-d-tag" :class="'k-' + selNode.kind"
                  :style="selNode.kind === 'party' ? { borderColor: roleColor(selNode.role), color: roleColor(selNode.role) } : null">{{ KIND_LABELS[selNode.kind] }}</span>
            <span class="cg-d-id">{{ selNode.id }}</span>
            <button class="cg-d-close" @click="clearSel">×</button>
          </div>
          <div v-if="selNode" class="cg-d-body">
            <template v-if="selNode.kind === 'party'">
              <h4>{{ selNode.label }}</h4>
              <dl>
                <dt>角色</dt><dd>{{ ROLE_LABELS[selNode.role] || selNode.role || "—" }}</dd>
                <dt>类型</dt><dd>{{ KIND2_LABELS[selNode.kind2] || selNode.kind2 || "—" }}</dd>
                <dt v-if="selNode.note">备注</dt><dd v-if="selNode.note">{{ selNode.note }}</dd>
              </dl>
              <h5>参与事件</h5><div class="cg-chips"><span v-if="!selNode.events.length" class="cg-none">无</span><span v-for="id in selNode.events" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
              <h5>涉及诉请</h5><div class="cg-chips"><span v-if="!selNode.claims.length" class="cg-none">无</span><span v-for="id in selNode.claims" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
            </template>
            <template v-else-if="selNode.kind === 'claim'">
              <h4>{{ selNode.label }}</h4>
              <div class="cg-d-amount">{{ money(selNode.amount) }}</div>
              <dl>
                <dt>请求方</dt><dd>{{ nodeName(selNode.party) }}</dd>
                <dt>相对方</dt><dd>{{ nodeName(selNode.against) }}</dd>
                <dt>法律依据</dt><dd>{{ selNode.legal_basis || "—" }}</dd>
                <template v-if="selNode.basis">
                  <dt>时效</dt>
                  <dd>{{ selNode.basis }}：{{ selNode.start || "?" }} 起算，{{ selNode.expiry || "?" }} 届满
                    <span class="cg-badge" :class="'v-' + (VERDICT_CLASS[selNode.verdict] || 'none')">{{ VERDICT_LABELS[selNode.verdict] || "未判定" }}</span></dd>
                </template>
                <dt v-if="selNode.fee != null">诉讼费</dt>
                <dd v-if="selNode.fee != null">{{ money(selNode.fee) }}{{ selNode.halved ? "（减半）" : "" }}
                  <span v-if="selNode.fee_breakdown" class="cg-mono"><br>{{ selNode.fee_breakdown }}</span></dd>
              </dl>
              <template v-if="selNode.interruptions && selNode.interruptions.length">
                <h5>时效中断</h5>
                <ul class="cg-ints">
                  <li v-for="(i, idx) in selNode.interruptions" :key="idx">
                    {{ i.date || "?" }} · {{ INTERRUPTION_LABELS[i.type] || i.type || "?" }}<template v-if="i.note"> · {{ i.note }}</template>
                  </li>
                </ul>
              </template>
              <h5>证明证据</h5><div class="cg-chips"><span v-if="!selNode.evidence.length" class="cg-none">无</span><span v-for="id in selNode.evidence" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
              <h5>争议焦点</h5><div class="cg-chips"><span v-if="!selNode.issues.length" class="cg-none">无</span><span v-for="id in selNode.issues" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
            </template>
            <template v-else-if="selNode.kind === 'event'">
              <h4>{{ selNode.title || selNode.label }}</h4>
              <div class="cg-d-date">{{ selNode.date || "日期不详" }}</div>
              <p v-if="selNode.description">{{ selNode.description }}</p>
              <h5>参与人</h5><div class="cg-chips"><span v-if="!selNode.parties.length" class="cg-none">无</span><span v-for="id in selNode.parties" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
              <h5>关联证据</h5><div class="cg-chips"><span v-if="!selNode.evidence.length" class="cg-none">无</span><span v-for="id in selNode.evidence" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
            </template>
            <template v-else-if="selNode.kind === 'evidence'">
              <h4>{{ selNode.label }}</h4>
              <dl>
                <dt>形式</dt><dd>{{ EVIDENCE_FORM_LABELS[selNode.form] || selNode.form || "—" }}</dd>
                <dt v-if="selNode.path">位置</dt><dd v-if="selNode.path" class="cg-mono">{{ selNode.path }}</dd>
                <dt v-if="selNode.note">备注</dt><dd v-if="selNode.note">{{ selNode.note }}</dd>
              </dl>
              <h5>证明诉请</h5><div class="cg-chips"><span v-if="!selNode.proves.length" class="cg-none">无</span><span v-for="id in selNode.proves" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
            </template>
            <template v-else>
              <h4>{{ selNode.title || selNode.label }}</h4>
              <p v-if="selNode.summary">{{ selNode.summary }}</p>
              <h5>涉及诉请</h5><div class="cg-chips"><span v-if="!selNode.claims.length" class="cg-none">无</span><span v-for="id in selNode.claims" :key="id" class="cg-chip" @click="selectNode(id)">{{ id }}</span></div>
            </template>
          </div>

          <!-- edge detail -->
          <div v-if="selEdge" class="cg-d-head">
            <span class="cg-d-tag k-edge">{{ EDGE_KIND_LABELS[selEdge.kind] || selEdge.kind }}</span>
            <button class="cg-d-close" @click="clearSel">×</button>
          </div>
          <div v-if="selEdge" class="cg-d-body">
            <h4>{{ nodeName(selEdge.source) }} → {{ nodeName(selEdge.target) }}</h4>
            <dl>
              <dt v-if="selEdge.label && selEdge.kind === 'relation'">类型</dt>
              <dd v-if="selEdge.label && selEdge.kind === 'relation'">{{ selEdge.label }}</dd>
              <dt v-if="selEdge.description">说明</dt><dd v-if="selEdge.description">{{ selEdge.description }}</dd>
              <dt v-if="selEdge.start">期间</dt><dd v-if="selEdge.start">{{ selEdge.start }} 至 {{ selEdge.end || "今" }}</dd>
            </dl>
          </div>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
#casegraph { height: 100%; flex: 1; display: flex; flex-direction: column; min-height: 0;
            overflow: hidden; padding: 14px 16px; font: 13px var(--sans); color: var(--text); }

/* ── head ── */
.cg-head { display: flex; flex-direction: column; gap: 8px; padding: 4px 2px 12px; }
.cg-row1 { display: flex; align-items: center; gap: 18px; }
.cg-row2 { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.cg-title { font-size: 15px; font-weight: 600; letter-spacing: .2px; }
.cg-total { font: 12px var(--mono); color: var(--text-4); }
.cg-total b { color: var(--amber); font-weight: 600; }
.cg-browser { margin-left: auto; border: 1px solid var(--brand); color: var(--brand);
  background: var(--bg-raise); padding: 3px 12px; border-radius: 14px; cursor: pointer; font-size: 12px; }
.cg-browser:hover { background: var(--tint-green); }
.cg-filters { display: flex; gap: 6px; }
.cg-filters button { border: 1px solid var(--border); background: var(--bg-raise); color: var(--text-2);
  padding: 3px 12px; border-radius: 14px; cursor: pointer; font-size: 12px; }
.cg-filters button.on { border-color: var(--text-3); background: var(--text-2); color: var(--bg-editor); }
.cg-legend { display: flex; gap: 12px; align-items: center; font-size: 11px; color: var(--text-4); flex-wrap: wrap; }
.cg-lg { display: inline-flex; align-items: center; gap: 4px; }

/* ── canvas + detail panel ── */
.cg-main { flex: 1; display: flex; min-height: 0; gap: 12px; }
.cg-graph { flex: 1; position: relative; overflow: hidden;
            border: 1px solid var(--border); border-radius: 10px; background: var(--bg-editor); }
.cg-graph canvas { display: block; cursor: grab; }
.cg-graph canvas:active { cursor: grabbing; }
.cg-hint { position: absolute; right: 12px; bottom: 10px; text-align: right;
           color: var(--text-4); font: 10.5px var(--mono); pointer-events: none; opacity: .85; }
.cg-detail { flex: none; width: 320px; border: 1px solid var(--border); border-radius: 10px;
             background: var(--bg-raise); overflow-y: auto; padding: 12px 14px; }
.cg-d-head { display: flex; align-items: center; gap: 8px; padding-bottom: 10px;
             border-bottom: 1px solid var(--border); margin-bottom: 10px; }
.cg-d-tag { font-size: 11px; padding: 1px 8px; border-radius: 10px; background: var(--bg-editor);
            border: 1px solid var(--border); color: var(--text-3); }
.cg-d-tag.k-party { border-color: var(--blue); color: var(--blue); }
.cg-d-tag.k-claim { border-color: var(--brand); color: var(--brand); }
.cg-d-tag.k-issue { border-color: var(--amber); color: var(--amber); }
.cg-d-tag.k-evidence { border-style: dashed; }
.cg-d-tag.k-edge { border-color: var(--text-4); }
.cg-d-id { font: 11px var(--mono); color: var(--text-4); }
.cg-d-close { margin-left: auto; border: 0; background: none; color: var(--text-4);
              font-size: 16px; cursor: pointer; padding: 0 4px; }
.cg-d-close:hover { color: var(--text-2); }
.cg-d-body h4 { margin: 0 0 6px; font-size: 14px; }
.cg-d-amount { font-size: 20px; font-weight: 700; margin-bottom: 8px; color: var(--amber); }
.cg-d-date { font: 12px var(--mono); color: var(--text-4); margin-bottom: 8px; }
.cg-d-body p { margin: 0 0 8px; font-size: 12.5px; }
.cg-d-body dl { margin: 0 0 8px; font-size: 12.5px; }
.cg-d-body dt { float: left; clear: left; width: 64px; color: var(--text-4); }
.cg-d-body dd { margin: 0 0 4px 72px; color: var(--text-2); }
.cg-d-body h5 { margin: 10px 0 4px; font-size: 11px; color: var(--text-4); }
.cg-chips { display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 8px; }
.cg-chip { font: 11px var(--mono); padding: 1px 8px; border-radius: 10px; background: var(--bg-editor);
           border: 1px solid var(--border); color: var(--text-3); cursor: pointer; }
.cg-chip:hover { border-color: var(--brand); color: var(--brand); }
.cg-none { color: var(--text-4); font-size: 12px; }
.cg-ints { margin: 0 0 8px; padding-left: 18px; font-size: 12px; color: var(--text-2); }
.cg-ints li { margin-bottom: 3px; }
.cg-badge { font-size: 11px; padding: 1px 8px; border-radius: 10px; margin-left: 6px; }
.cg-badge.v-ok { background: var(--tint-green); color: var(--brand); }
.cg-badge.v-bad { background: rgba(235, 54, 28, .12); color: var(--red); }
.cg-badge.v-warn { background: rgba(208, 165, 60, .14); color: var(--amber); }
.cg-badge.v-none { background: var(--bg-editor); color: var(--text-4); }
.cg-mono { font: 11px var(--mono); color: var(--text-4); }

/* ── empty state ── */
.cg-empty { margin: auto; text-align: center; max-width: 440px; padding: 40px 0; }
.cg-empty-ic { color: var(--text-4); padding-bottom: 14px; }
.cg-empty-t { font-size: 15px; font-weight: 600; color: var(--text-2); padding-bottom: 8px; }
.cg-empty-m { font-size: 12.5px; color: var(--text-4); line-height: 1.7; }
</style>
