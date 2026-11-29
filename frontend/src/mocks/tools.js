/* ================= Tools (lawyer-facing agent capabilities) =================
   What the agent is allowed to do, in the lawyer's language — not the infra
   behind it (engines/ports live in the standalone browser/ viewers).
   One list for both surfaces: the sidebar panel shows `installed` tools,
   the Tool Market doc shows everything (VS Code extensions model — browse,
   install, and the card appears in the panel; remove it from the panel).
   `status` is tool health (up/off), `on` is the lawyer's permission switch. */
import { reactive } from "vue";

export const TOOLS = reactive([
  // Installed out of the box
  { id: "search",   name: "文档检索",      tag: "文件",    desc: "检索案件文件与法规",       status: "up", on: true,  installed: true },
  { id: "evidence", name: "证据分析",    tag: "案件",     desc: "盘点证据并对照清单标记缺口",  status: "up", on: true,  installed: true },
  { id: "draft",    name: "文书起草",    tag: "文书",    desc: "根据案件材料起草诉状与函件",     status: "up", on: true,  installed: true },
  { id: "missing",  name: "缺失文档核查",   tag: "跟踪", desc: "跟踪每个案件还缺哪些材料",             status: "up", on: true,  installed: true },
  // On the market shelf
  { id: "statute",   name: "法条检索",      tag: "检索", desc: "查找适用法条并精确援引",  status: "up", on: false, installed: false },
  { id: "limitation",name: "诉讼时效计算器", tag: "期限", desc: "根据案件事实计算诉讼时效",   status: "up", on: false, installed: false },
  { id: "filing",    name: "立案准备核查",tag: "跟踪", desc: "提交前核查立案材料是否齐全",     status: "up", on: false, installed: false },
  { id: "fees",      name: "诉讼费计算器",  tag: "费用",  desc: "按诉讼标的额与管辖法院估算诉讼费",    status: "up", on: false, installed: false },
  { id: "email",     name: "邮件起草",        tag: "沟通",    desc: "以您的语气起草给委托人及对方律师的邮件", status: "up", on: false, installed: false },
  { id: "notes",     name: "会议纪要",         tag: "沟通",    desc: "将委托人通话摘要归档进案件",        status: "up", on: false, installed: false },
]);

export const installedTools = () => TOOLS.filter(t => t.installed);
