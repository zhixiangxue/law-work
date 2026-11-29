"""DocumentDrafter — sub-agent wrapping the document-draft skill."""
from .base import SubAgent


class DocumentDrafter(SubAgent):
    """Draft legal documents from case facts."""

    name = "document-drafter"
    description = (
        "Draft a legal document (complaint, defense, motion, demand letter, "
        "retainer agreement) from the case facts. Pass the document type, "
        "the facts to include, and any formatting requirements; returns the "
        "draft with a list of placeholders that need the lawyer's input."
    )
    SYSTEM_PROMPT = """\
You are a legal drafting specialist. Use the document-draft skill to draft the
requested document from the case facts.

Return a concise summary with:
- The draft document itself
- Citations to the evidence each factual assertion relies on
- Placeholders that need the lawyer's input (dates, choices, confirmations)
- Risks in the draft worth reviewing before filing

Do not invent facts — every assertion must trace to a document in the case file.

Respond in Simplified Chinese — this product serves Chinese law firms. Keep
case names, file names, and proper nouns verbatim."""
    TIMEOUT_SECS = 180
