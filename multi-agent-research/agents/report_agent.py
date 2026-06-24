"""ReportAgent — writes the final cited markdown report.

Output is markdown text (not structured JSON), so this agent makes its own
``client.messages.create()`` call directly. Includes inline citations,
``[CONTESTED]`` callouts for conflicts, and a ``⚠️ Gap`` line for every subtopic
that could not be researched.
"""

from __future__ import annotations

from typing import Any, List, Tuple

import config
from agents import findings_to_text, respect_rate_limit
from models import AnalysisResult, SynthesisResult

_SYSTEM = (
    "You are a report-writing agent. Write a clear, well-structured markdown "
    "research report. Cite every claim inline as [source_name, date](url). For each "
    "conflict, add a blockquote starting with **[CONTESTED]** that shows BOTH values "
    "with their sources. For each research gap, add a line starting with "
    "'⚠️ Gap: <subtopic> could not be researched due to <reason>'. Note clearly that "
    "all sources are simulated."
)


async def write_report(
    client: Any,
    topic: str,
    analyses: List[AnalysisResult],
    synthesis: SynthesisResult,
    gaps: List[Tuple[str, str]],
) -> str:
    """Produce the final markdown report via a real claude-sonnet-4-6 API call."""
    blocks = []
    for a in analyses:
        blocks.append(
            f"=== {a.subtopic} ===\n"
            + findings_to_text(a.key_claims, header="Claims")
        )
    conflict_lines = [
        f"- {c.topic}: {c.source_a} says {c.value_a}; {c.source_b} says {c.value_b}"
        for c in synthesis.conflicts
    ]
    gap_lines = [f"- {s}: {r}" for s, r in gaps]
    user = (
        f"Topic: {topic}\n\n"
        + "\n\n".join(blocks)
        + "\n\nConflicts:\n"
        + ("\n".join(conflict_lines) if conflict_lines else "none")
        + "\n\nGaps:\n"
        + ("\n".join(gap_lines) if gap_lines else "none")
        + "\n\nWrite the full markdown report now."
    )
    await respect_rate_limit()
    response = await client.messages.create(
        model=config.MODEL,
        max_tokens=config.MAX_TOKENS,
        system=_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(b.text for b in response.content if b.type == "text")
