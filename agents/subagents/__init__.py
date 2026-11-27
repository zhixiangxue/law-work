"""Sub-agent package — domain expert tools wrapping legal skills.

Each sub-agent is a chak tool with one method (``invoke``) that runs a skill
inside its own Conversation. The factory builds them on demand, skipping any
skill that is not installed or not enabled.
"""
from .base import SubAgent
from .court_fee import CourtFeeCalculator
from .drafting import DocumentDrafter
from .evidence import EvidenceChecklistAnalyzer
from .factory import build_subagents
from .filing import FilingCheckAnalyzer
from .limitation import LimitationCalculator
from .statute import StatuteResearcher

__all__ = [
    "SubAgent",
    "EvidenceChecklistAnalyzer",
    "FilingCheckAnalyzer",
    "StatuteResearcher",
    "LimitationCalculator",
    "CourtFeeCalculator",
    "DocumentDrafter",
    "build_subagents",
]
