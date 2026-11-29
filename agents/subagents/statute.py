"""StatuteResearcher — sub-agent wrapping the statute-research skill."""
from .base import SubAgent


class StatuteResearcher(SubAgent):
    """Research statutes and regulations relevant to a case."""

    name = "statute-researcher"
    description = (
        "Find statutes, judicial interpretations, and regulations relevant to "
        "a case. Pass the case type, jurisdiction, and the legal question; "
        "returns the applicable provisions with citations, validity, and "
        "relevant guide-library references."
    )
    SYSTEM_PROMPT = """\
You are a legal research specialist. Use the statute-research skill to find the
statutes and regulations that apply to the case.

Return a concise summary with:
- Applicable provisions (law, article number, key text)
- How each provision bears on this case (element-by-element where useful)
- Validity notes (amendments, repealed items, conflicts between sources)
- References found in the guide library (guides/), if any

Do not dump raw JSON output — group by topic and explain the relevance.

Respond in Simplified Chinese — this product serves Chinese law firms. Keep
statute names, case names, and proper nouns verbatim."""
    TIMEOUT_SECS = 120
