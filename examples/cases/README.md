# Example Cases - Test Fixture Generation Standard

> This directory contains synthetic case files for system testing.
> Each case is a complete, self-consistent documentation set designed
> to exercise specific legal skills and edge cases.

## Current Cases

| # | Case | Type | Stage | Docs | Key Test Focus |
|---|---|---|---|---|---|
| 1 | mitchell-v-sunrise-realty | Contract | Filed | 8 | Evidence sufficiency, limitation period, court-fee estimate |
| 2 | chen-v-bright-futures | Labor | Retained | 5 | Unlawful dismissal evidence, electronic records, arbitration vs litigation |

---

## How to Create a New Case

### Step 1: Pick a case type

Use the case-type list from the New Case form (`workrepo.CASE_TYPES`):
Contract, Labor, Family, Debt, Tort, Property, Corporate, Criminal, Other.

### Step 2: Define the party story

Sketch out a realistic dispute. The story should answer three questions:

1. **Who are the parties?** - Individual vs company, client vs opposing.
2. **What is the claim?** - Breach, unpaid wages, property damage... and the amount.
3. **Which forum?** - Court (district / intermediate), arbitration, or mediation.

The answers determine which [Document Buckets](#document-buckets) are needed.

### Step 3: Lock down the facts

Every fixture must be **factually self-consistent**. This is the most important rule.
- The amount in `case.yaml` matches the receipts and the claim in the filing.
- Dates respect the limitation period; deadlines are internally consistent.
- Every exhibit in the buckets is referenced by `ai/profile.ai`.

---

## Document Buckets

`case.yaml` plus five advisory buckets, scaffolded by `workrepo.create_case`:

```
cases/<slug>/
├── case.yaml              # structured facts (machine-managed)
├── 1-parties/             # IDs, registration records, powers of attorney
├── 2-evidence/            # contracts, receipts, records — the proof
├── 3-legal-docs/          # filings, judgments, notarized instruments
├── 4-assets/              # property, accounts — enforcement targets
├── 5-correspondence/      # demand letters, emails, transcripts
├── notes/                 # intake and follow-up call notes
└── ai/                    # clerk-maintained: profile.ai, drafts
```

## case.yaml structure

```yaml
schema: 1
name: Mitchell v. Sunrise Realty
type: Contract
stage: filed
amount: 680000
court: Haidian District Court
parties:
  - name: Sarah Mitchell
    kind: Individual
    role: client
  - name: Sunrise Realty Co., Ltd.
    kind: Company
    role: opposing
created: 2026-07-15
```

## PROFILE.md structure

```markdown
# <Case Name> - <Type>, <Court>

## Snapshot
- Parties, type, claim amount, stage, forum

## Facts
- Chronology of key events with dates

## Legal read
- Claim elements, applicable rules, limitation period

## Evidence map
- Each exhibit → what it proves

## Open items
- What's still missing or pending

## My read
- Lawyer's qualitative assessment

## Open questions
- Items to verify with the court or client
```

## ai/profile.ai structure

```markdown
# <Case Name> - clerk

> Maintained by clerk - as of <date>
> Verifiable facts with sources. Judgement and strategy live in PROFILE.md.

## Case
- type, stage, court, claim amount (each with source citation)

## Parties
- Name, kind, role, contact (with sources)

## Facts & Evidence
- Each key fact with its supporting exhibit

## Procedure & Deadlines
- Limitation period, filing dates, next deadlines

## Assets
- Known property / accounts of the opposing party

## Documents on file
- Full file listing by bucket

## Open items
- Pending documents and conditions

## Context
- Chronological log of key events (intake call, etc.)
```

## notes/intake-call-MMDD.txt

Free-form intake call notes. Should capture:
- Parties and the dispute in their own words
- Claim type, amount, and forum
- Key evidence mentioned (and whether it exists)
- Lawyer's qualitative read
- Next steps
