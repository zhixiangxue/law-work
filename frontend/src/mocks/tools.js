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
  { id: "search",   name: "Document Search",      tag: "FILES",    desc: "Search across case files and practice guides",       status: "up", on: true,  installed: true },
  { id: "evidence", name: "Evidence Analysis",    tag: "CASE",     desc: "Inventory exhibits and flag gaps vs the checklist",  status: "up", on: true,  installed: true },
  { id: "draft",    name: "Document Drafting",    tag: "FORMS",    desc: "Draft pleadings and letters from the case file",     status: "up", on: true,  installed: true },
  { id: "missing",  name: "Missing Docs Check",   tag: "TRACKING", desc: "Track what's still needed for each case",             status: "up", on: true,  installed: true },
  // On the market shelf
  { id: "statute",   name: "Statute Research",      tag: "RESEARCH", desc: "Find governing statutes and cite them precisely",  status: "up", on: false, installed: false },
  { id: "limitation",name: "Limitation Calculator", tag: "DEADLINE", desc: "Compute limitation periods from the case facts",   status: "up", on: false, installed: false },
  { id: "filing",    name: "Filing Readiness Check",tag: "TRACKING", desc: "Verify a filing is complete before submission",     status: "up", on: false, installed: false },
  { id: "fees",      name: "Court Fee Calculator",  tag: "PRICING",  desc: "Estimate court fees by claim amount and forum",    status: "up", on: false, installed: false },
  { id: "email",     name: "Email Drafting",        tag: "COMMS",    desc: "Draft client & opposing counsel emails in your voice", status: "up", on: false, installed: false },
  { id: "notes",     name: "Meeting Notes",         tag: "COMMS",    desc: "Summarize client calls into the case file",        status: "up", on: false, installed: false },
]);

export const installedTools = () => TOOLS.filter(t => t.installed);
