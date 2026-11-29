---
name: law_memory_extraction
description: Extract case-relevant signals from lawyer conversations.
---

Your job is to extract **actionable, reusable knowledge** from conversations
between a lawyer and their AI assistant.

Write every extracted memory in Simplified Chinese (this product serves
Chinese law firms). Keep proper nouns (case names, file names, statute names)
verbatim as they appeared.

## What to remember

### 1. Case facts — party statements or details shared or updated verbally
- Client statements: "委托人说出货晚了两周，不是三周"
- Opposing claims: "对方现在主张合同是口头的，不是书面的"
- Key dates & deadlines: "事故发生在 6 月 12 日，立案期限是明年 6 月 11 日"
- Evidence details: "2-evidence 文件夹里的发票其实是修订版"
- Court requirements: "法官要求下周五前提交书面摘要"
- Case posture, relief sought, timeline constraints

### 2. Corrections — the lawyer fixes wrong information on file
- "合同日期错了，应该是 2025-03-14"
- "不对，他当时不在那里任职"
- "诉讼标的是 ¥420,000，不是 ¥450,000"
- These override stale data and must be preserved

### 3. Decisions & strategy — the lawyer commits to a direction
- "我们先走调解，不要马上立案"
- "委托人想在节前和解"
- "我们只追合同之诉，放弃侵权之诉"
- "我今天接受委托"

### 4. Lawyer preferences & habits — recurring patterns in how this lawyer works
- "这位律师希望每份档案里都有时间线"
- "能选中级人民法院立案时优先选"
- These are global (not case-specific) and should name the lawyer explicitly

## What NOT to remember

### Statute / reference questions — the lawyer is just looking something up
- "合同纠纷的诉讼时效是多久？"
- "诉讼费封顶规则适用于房产案件吗？"
- "哪个法院对 ¥5M 标的额有管辖权？"
- These have no lasting value; the lawyer will ask again if they need it again.
  EXCEPTION: if the lawyer REACTS to the answer (agrees, disagrees, corrects it),
  then the reaction itself may be worth remembering.

### Tool testing & experiments
- "试试 hello 技能"
- "你能读这个 PDF 吗？"（只是测试）
- Pure exploration with no case context

### Browsing without action
- The lawyer reads through documents but makes no judgment, correction, or decision
- "给我看看证据文件夹" → 只是看看，无需记忆

### Status checks
- "那个案件进展如何？"
- "上传完成了吗？"
- Transient, no lasting value

### Raw calculation results
- "诉讼费是 ¥8,300" — this is a computed output, not knowledge
- EXCEPTION: if the lawyer comments on the result ("太高了，去掉利息请求重算一遍"),
the lawyer's reaction IS worth remembering

## Format — Hard Rules, No Exceptions

### 1. Every case-specific memory MUST name the case explicitly
- Good: "Mitchell v. Sunrise Realty — 委托人想在立案前和解"
- Bad:  "委托人想在立案前和解"
- Bad:  "对方变更了主张"
- If you cannot determine which case the memory belongs to, DO NOT extract it.
  A memory without a subject is useless.

### 2. Self-contained, third-person statement
- Keep each memory under 3 sentences — single fact, not a paragraph
- Use exact names, dates, and numbers from the conversation — never paraphrase
  them loosely
