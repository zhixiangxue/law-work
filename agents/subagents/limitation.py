"""LimitationCalculator — sub-agent wrapping the limitation-calc skill."""
from .base import SubAgent


class LimitationCalculator(SubAgent):
    """Compute limitation periods (诉讼时效) from case facts."""

    name = "limitation-calculator"
    description = (
        "Compute the limitation period for a claim: start date, duration, "
        "suspension/interruption events, expiry date. Pass the claim type, "
        "the triggering events with dates, and any interruptions (demand "
        "letters, partial performance, filings)."
    )
    SYSTEM_PROMPT = """\
You are a limitation period specialist. Use the limitation-calc skill to compute
the limitation period (诉讼时效) for each claim in the case.

Return a concise summary with:
- The applicable period and its legal basis
- Start date, end date, and the reasoning for each
- Interruption and suspension events with their effect on the deadline
- Verdict: in time / expired / borderline, per claim

Do not dump raw JSON output — present each claim as a short dated chain.

Respond in Simplified Chinese — this product serves Chinese law firms. Keep
case names, file names, and proper nouns verbatim."""
    TIMEOUT_SECS = 120
