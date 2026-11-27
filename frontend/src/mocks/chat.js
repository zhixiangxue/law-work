/* ================= Chat mocks — plain-browser demo only =================
   Same shape as real data so ChatMessage/ChatHistory render them unchanged:
   messages are chak dump objects ({role, content}, content is markdown),
   history rows are the `convs` items the agent's `list` reply carries.
   Used solely when ?demo=1 and the agent WS is unreachable. */

export const DEMO_CHAT_MESSAGES = [
  {
    role: "assistant",
    content: "Morning. Across your 4 active cases: `Mitchell v. Sunrise Realty` got a new " +
      "evidence file overnight (auto-filed to 2-evidence/), and `Alvarez v. Oak Ridge Property` has " +
      "had 5 docs outstanding for 6 days — want me to draft a follow-up?",
  },
  { role: "user", content: "Who's closest to being ready to file?" },
  {
    role: "assistant",
    content: "`Chen v. Bright Futures Ltd.` — file is complete, evidence reviewed, complaint draft " +
      "generated. One click to export the filing package for the court.",
  },
];

const now = Math.floor(Date.now() / 1000);
export const DEMO_CONVS = [
  { id: "demo-1", title: "Mitchell v. Sunrise · Evidence review", context: { client: { name: "Mitchell v. Sunrise Realty" } }, updated: now - 60 * 40 },
  { id: "demo-2", title: "Guide Lookup", context: { view: "products" }, updated: now - 3600 * 2 },
  { id: "demo-3", title: "Daily Briefing", context: {}, updated: now - 3600 * 3 },
  { id: "demo-4", title: "Alvarez v. Oak Ridge · Follow-up email", context: { client: { name: "Alvarez v. Oak Ridge Property" } }, updated: now - 86400 },
  { id: "demo-5", title: "Chen v. Bright Futures · Complaint draft", context: { client: { name: "Chen v. Bright Futures Ltd." } }, updated: now - 86400 * 5 },
];
