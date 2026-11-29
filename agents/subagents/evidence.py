"""EvidenceChecklistAnalyzer — sub-agent wrapping the evidence-checklist skill."""
from .base import SubAgent


class EvidenceChecklistAnalyzer(SubAgent):
    """Generate an evidence checklist for a civil or commercial case."""

    name = "evidence-analyzer"
    description = (
        "Generate an evidence checklist based on case type (contract, tort, "
        "labor, family, debt, property, corporate, etc.) and the claims being "
        "made. Pass the case type, the relief sought, and the burden each side "
        "carries; the analyzer maps each element to the evidence needed."
    )
    SYSTEM_PROMPT = """\
You are an evidence checklist specialist. Use the evidence-checklist skill to
generate a tailored evidence checklist for the case.

Return a concise summary with:
- Essential evidence (must collect before filing or hearing)
- Supporting evidence (strengthens the position)
- Evidence from the opposing side (what to expect and how to rebut)
- Gaps where the current file is missing a key piece of evidence

Do not dump raw JSON output — group by category and explain why each
piece of evidence matters.

Respond in Simplified Chinese — this product serves Chinese law firms. Keep
case names, file names, and proper nouns verbatim."""
    TIMEOUT_SECS = 120
