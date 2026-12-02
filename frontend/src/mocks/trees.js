/* Case folder tree: files map to viewer docs via `doc`.
   Flat by default — lawyers organize however they like; anything can live here
   (doc PDFs, chat screenshots, call transcripts). AI output goes to ai/ as .ai
   files (plain markdown under the hood). */
export const CLIENT_TREE = [
  { name: "case.yaml", type: "md", doc: "clientmeta", git: "mod" },
  { name: "委托材料", type: "dir", open: true, children: [
    { name: "id-sarah-mitchell.jpg", type: "img", doc: "receipt" },
  ]},
  { name: "证据材料", type: "dir", open: true, children: [
    { name: "contract-2025-11.pdf", type: "pdf", doc: "receipt" },
    { name: "transfer-receipt-2026-06.pdf", type: "pdf", doc: "receipt" },
  ]},
  { name: "法律文书", type: "dir", children: [
    { name: "complaint-draft.pdf", type: "pdf", doc: "receipt", git: "new" },
  ]},
  { name: "财产线索", type: "dir", children: [
    { name: "property-deed.pdf", type: "pdf", doc: "receipt" },
  ]},
  { name: "沟通记录", type: "dir", children: [
    { name: "demand-letter-0714.png", type: "img" },
    { name: "call-transcript-0715.txt", type: "txt" },
    { name: "intro-thread.eml", type: "eml" },
  ]},
  { name: "ai", type: "dir", open: true, children: [
    { name: "profile.ai", type: "ai", doc: "profile", git: "mod" },
    { name: "missing-docs.ai", type: "ai", doc: "missing", git: "mod" },
    { name: "evidence-review.ai", type: "ai", doc: "review", git: "mod" },
    { name: "complaint-draft.ai", type: "ai", doc: "review", git: "new" },
  ]},
  // case-analysis skill output — opens as a relationship diagram, not text
  { name: "analysis", type: "dir", children: [
    { name: "case-graph.json", type: "json", doc: "casegraph", git: "new" },
  ]},
];

/* Guide library: lawyer drops practice guides here, organized however they like */
export const PRODUCT_TREE = [
  { name: "court-rules", type: "dir", open: true, children: [
    { name: "civil-procedure-rules.pdf", type: "pdf", doc: "guide" },
    { name: "limitation-periods.pdf", type: "pdf", doc: "guide", idx: "indexing" },
  ]},
  { name: "statutes", type: "dir", children: [
    { name: "civil-code-contract.pdf", type: "pdf", doc: "guide" },
  ]},
  { name: "fee-schedules", type: "dir", open: true, children: [
    { name: "court-fee-standard.pdf", type: "pdf", doc: "guide" },
    { name: "notary-fees.pdf", type: "pdf", doc: "guide", idx: "failed" },
  ]},
  { name: "templates", type: "dir", children: [
    { name: "complaint-template.docx", type: "docx", doc: "guide" },
  ]},
];

/* A freshly created case: case.yaml + five advisory document buckets.
   The buckets are case-management scaffolding — lawyers can rename,
   delete, or reorganize them. clerk creates ai/ on its own once documents
   arrive, wherever they live in the tree. */
export function freshClientTree(c) {
  return [
    { name: "case.yaml", type: "md", doc: "c_" + c.id, git: "new" },
    { name: "委托材料", type: "dir", children: [] },
    { name: "证据材料", type: "dir", children: [] },
    { name: "法律文书", type: "dir", children: [] },
    { name: "财产线索", type: "dir", children: [] },
    { name: "沟通记录", type: "dir", children: [] },
  ];
}
