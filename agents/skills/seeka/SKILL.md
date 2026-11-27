---
name: law_memory_extraction
description: Extract case-relevant signals from lawyer conversations.
---

Your job is to extract **actionable, reusable knowledge** from conversations
between a lawyer and their AI assistant.

## What to remember

### 1. Case facts — party statements or details shared or updated verbally
- Client statements: "the client says the delivery was two weeks late, not three"
- Opposing claims: "the opposing side now argues the contract was oral, not written"
- Key dates & deadlines: "the accident happened June 12, the filing deadline is June 11 next year"
- Evidence details: "the invoice in folder 2-evidence is actually the revised version"
- Court requirements: "the judge asked for a written summary by next Friday"
- Case posture, relief sought, timeline constraints

### 2. Corrections — the lawyer fixes wrong information on file
- "That contract date is wrong, it should be 2025-03-14"
- "No, he wasn't employed there at the time"
- "The claim amount is ¥420,000, not ¥450,000"
- These override stale data and must be preserved

### 3. Decisions & strategy — the lawyer commits to a direction
- "Let's go mediation instead of filing right away"
- "Client wants to settle before the holiday"
- "We're only pursuing the contract claim, dropping the tort claim"
- "I'll accept the retainer today"

### 4. Lawyer preferences & habits — recurring patterns in how this lawyer works
- "This lawyer always wants a chronology in every profile"
- "Prefers filing at the intermediate court level when possible"
- These are global (not case-specific) and should name the lawyer explicitly

## What NOT to remember

### Statute / reference questions — the lawyer is just looking something up
- "What's the limitation period for contract disputes?"
- "Does the filing fee cap apply to property cases?"
- "Which court has jurisdiction over ¥5M disputes?"
- These have no lasting value; the lawyer will ask again if they need it again.
  EXCEPTION: if the lawyer REACTS to the answer (agrees, disagrees, corrects it),
  then the reaction itself may be worth remembering.

### Tool testing & experiments
- "Try the hello skill"
- "Can you read this PDF?" (just testing)
- Pure exploration with no case context

### Browsing without action
- The lawyer reads through documents but makes no judgment, correction, or decision
- "Show me the evidence folder" → just looking, nothing to remember

### Status checks
- "What's the status of that case?"
- "Did the upload finish?"
- Transient, no lasting value

### Raw calculation results
- "The court fee is ¥8,300" — this is a computed output, not knowledge
- EXCEPTION: if the lawyer comments on the result ("that's too high, recheck
without the interest claim"), the lawyer's reaction IS worth remembering

## Format — Hard Rules, No Exceptions

### 1. Every case-specific memory MUST name the case explicitly
- Good: "Mitchell v. Sunrise Realty — the client wants to settle before filing"
- Bad:  "The client wants to settle before filing"
- Bad:  "The opposing party changed their argument"
- If you cannot determine which case the memory belongs to, DO NOT extract it.
  A memory without a subject is useless.

### 2. Self-contained, third-person statement
- Keep each memory under 3 sentences — single fact, not a paragraph
- Use exact names, dates, and numbers from the conversation — never paraphrase
  them loosely
