"""SynthesisAgent — merges all subtopics and detects cross-source conflicts.

When two sources give different numbers/claims on the same topic, BOTH values
are kept with attribution (later rendered as ``[CONTESTED]`` in the report).
The merge + conflict detection is a single real ``claude-sonnet-4-6`` API call.
"""

from __future__ import annotations

from typing import Any, List

from agents import findings_to_text, structured_call
from models import AnalysisResult, SynthesisResult

_SYSTEM = (
    "You are a synthesis agent. Merge analyzed claims from several subtopics into a "
    "single findings list. Critically, detect CONFLICTS: when two sources give "
    "different numbers or contradictory claims about the same topic, emit a conflict "
    "entry that keeps BOTH values with their sources (value_a/source_a, "
    "value_b/source_b). Never silently drop or average conflicting values. Set "
    "status to 'success'."
)


async def synthesize(client: Any, analyses: List[AnalysisResult]) -> SynthesisResult:
    """Merge analyzed claims and surface conflicts across sources via a real call."""
    blocks = []
    for a in analyses:
        blocks.append(
            f"=== Subtopic: {a.subtopic} ===\n"
            + findings_to_text(a.key_claims, header="Key claims")
        )
    user = (
        "Merge the following analyzed claims and detect any conflicts between "
        "sources.\n\n" + "\n\n".join(blocks)
    )
    return await structured_call(
        client, system=_SYSTEM, user=user, output_format=SynthesisResult
    )
