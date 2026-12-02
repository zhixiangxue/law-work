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
  // On the market shelf
  { id: "email",     name: "邮件起草",        tag: "沟通",    desc: "以您的语气起草给委托人及对方律师的邮件", status: "up", on: false, installed: false },
  { id: "notes",     name: "会议纪要",         tag: "沟通",    desc: "将委托人通话摘要归档进案件",        status: "up", on: false, installed: false },
]);

export const installedTools = () => TOOLS.filter(t => t.installed);
