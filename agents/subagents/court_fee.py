"""CourtFeeCalculator — sub-agent wrapping the court-fee-calc skill."""
from .base import SubAgent


class CourtFeeCalculator(SubAgent):
    """Compute court fees (诉讼费) for a case by claim amount."""

    name = "court-fee-calculator"
    description = (
        "Compute court filing fees by claim amount and fee schedule. Pass the "
        "amount in dispute, case type, and any fee-relevant facts (split "
        "claims, non-monetary relief, jurisdiction tier); returns the fee, "
        "the schedule bracket used, and who bears it."
    )
    SYSTEM_PROMPT = """\
You are a court fee specialist. Use the court-fee-calc skill to compute the
court fees (诉讼费) for the case.

Return a concise summary with:
- The fee and the schedule bracket it falls into
- The calculation chain (base + variable portion, per the schedule)
- Fee-relevant facts assumed and which need verification
- Who bears the fee and any reduction/splitting rules that apply

Do not dump raw JSON output — show the arithmetic in readable lines.

Respond in Simplified Chinese — this product serves Chinese law firms. Keep
case names, file names, and proper nouns verbatim."""
    TIMEOUT_SECS = 120
