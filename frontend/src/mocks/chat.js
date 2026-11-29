/* ================= Chat mocks — plain-browser demo only =================
   Same shape as real data so ChatMessage/ChatHistory render them unchanged:
   messages are chak dump objects ({role, content}, content is markdown),
   history rows are the `convs` items the agent's `list` reply carries.
   Used solely when ?demo=1 and the agent WS is unreachable. */

export const DEMO_CHAT_MESSAGES = [
  {
    role: "assistant",
    content: "早上好。在您的 4 个进行中案件里：`米切尔 诉 旭日置业` 昨夜新增了一份证据文件" +
      "（已自动归档到 2-evidence/），`阿尔瓦雷斯 诉 橡树岭物业` 有 5 份文档已逾期 6 天未收齐 — " +
      "需要我起草一份跟进函吗？",
  },
  { role: "user", content: "哪个案件最接近可以立案？" },
  {
    role: "assistant",
    content: "`陈某 诉 光耀未来有限公司` — 材料已齐、证据已审查、起诉状草稿已生成。" +
      "一键即可导出向法院提交的立案材料包。",
  },
];

const now = Math.floor(Date.now() / 1000);
export const DEMO_CONVS = [
  { id: "demo-1", title: "米切尔 诉 旭日置业 · 证据审查", context: { client: { name: "Mitchell v. Sunrise Realty" } }, updated: now - 60 * 40 },
  { id: "demo-2", title: "法规检索", context: { view: "products" }, updated: now - 3600 * 2 },
  { id: "demo-3", title: "每日简报", context: {}, updated: now - 3600 * 3 },
  { id: "demo-4", title: "阿尔瓦雷斯 诉 橡树岭物业 · 跟进邮件", context: { client: { name: "Alvarez v. Oak Ridge Property" } }, updated: now - 86400 },
  { id: "demo-5", title: "陈某 诉 光耀未来 · 起诉状草稿", context: { client: { name: "Chen v. Bright Futures Ltd." } }, updated: now - 86400 * 5 },
];
