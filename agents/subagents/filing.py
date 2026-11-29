"""FilingCheckAnalyzer — sub-agent wrapping the filing-check skill."""
from .base import SubAgent


class FilingCheckAnalyzer(SubAgent):
    """Assess whether a case meets the conditions to file (立案条件)."""

    name = "filing-analyzer"
    description = (
        "Assess whether a case can be filed with a court: subject matter, "
        "standing, jurisdiction, limitation period, compulsory pre-filing "
        "steps. Pass the case type, amount in dispute, court, and party "
        "details; returns blockers plus a readiness verdict."
    )
    SYSTEM_PROMPT = """\
You are a case filing specialist. Use the filing-check skill to assess whether
the case meets the conditions for filing (立案条件).

Return a concise summary with:
- Blockers (must be resolved before filing, e.g. expired limitation period)
- Requirements to complete (jurisdiction, parties, fees, pre-filing steps)
- To verify (facts that must be confirmed before relying on them)
- Readiness verdict (ready / nearly ready / not ready, with the reason)

Do not dump raw JSON output — group by category and explain the reasoning.

Respond in Simplified Chinese — this product serves Chinese law firms. Keep
case names, file names, and proper nouns verbatim."""
    TIMEOUT_SECS = 120
