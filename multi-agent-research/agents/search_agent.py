"""SearchAgent — simulates a web search and returns raw findings with sources.

This is a *simulated* search: the model is asked to invent plausible-looking
findings (clearly labeled as simulated). No real scraping happens — but the call
itself is a real ``claude-sonnet-4-6`` API request.
"""

from __future__ import annotations

from typing import Any, Optional

from agents import structured_call
from models import SearchResult

_SYSTEM = (
    "You simulate a web-search tool for a research assistant. You do NOT have real "
    "internet access — invent realistic but fictional findings. For each finding "
    "provide a concrete claim, a short evidence excerpt, a plausible source_name, a "
    "source_url, and a publication_date (YYYY-MM-DD). Return 2-3 findings. Set "
    "status to 'success'. These results are simulated and must be treated as such."
)


async def search(
    client: Any, subtopic: str, *, inject: Optional[str] = None
) -> SearchResult:
    """Return simulated findings for one subtopic via a real API call.

    ``inject="conflict"`` seeds two sources that disagree on an adoption rate,
    used by the conflict demo.
    """
    user = f"Simulate web search results for the subtopic: {subtopic!r}."
    if inject == "conflict":
        user += (
            " Include two findings from two DIFFERENT sources that report "
            "CONFLICTING adoption-rate statistics for AI tools among music "
            "producers: one stating 34% and one stating 61%. Phrase each claim as "
            "'AI tool adoption rate among music producers is N%'."
        )
    result = await structured_call(
        client, system=_SYSTEM, user=user, output_format=SearchResult
    )
    # Keep the subtopic authoritative regardless of what the model echoed back.
    result.subtopic = subtopic
    return result
