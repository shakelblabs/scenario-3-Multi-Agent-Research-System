"""AnalysisAgent — distills search findings into key claims with evidence.

Receives ONLY one subtopic's search findings (restricted context). Each call is
a real ``claude-sonnet-4-6`` API request.
"""

from __future__ import annotations

from typing import Any

from agents import findings_to_text, structured_call
from models import AnalysisResult, SearchResult

_SYSTEM = (
    "You are an analysis agent. Given simulated search findings for a single "
    "subtopic, identify the strongest key claims and pair each with its supporting "
    "evidence and source attribution. Preserve source_name, source_url and "
    "publication_date exactly. Do not invent new sources. Set status to 'success'."
)


async def analyze(
    client: Any, subtopic: str, search_result: SearchResult
) -> AnalysisResult:
    """Analyze one subtopic's findings into key claims via a real API call."""
    user = (
        f"Subtopic: {subtopic!r}\n\n"
        + findings_to_text(search_result.findings, header="Search findings")
        + "\n\nExtract the key claims with evidence and attribution."
    )
    result = await structured_call(
        client, system=_SYSTEM, user=user, output_format=AnalysisResult
    )
    result.subtopic = subtopic
    return result
