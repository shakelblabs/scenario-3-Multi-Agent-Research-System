"""Coordinator — decomposes a topic, runs specialists, assembles the report.

Flow:
    decompose -> [4 subtopics]
    asyncio.gather( Search -> Analysis  for each subtopic )   # parallel fan-out
    -> Synthesis (merge + conflict detection)
    -> Report (cited markdown)
    -> save to output/report_<timestamp>.md

Each subtopic pipeline catches its own exceptions and returns a structured error
instead of crashing; the Coordinator turns those into "⚠️ Gap" notes.
"""

from __future__ import annotations

import asyncio
import os
from typing import Dict, FrozenSet, List, Optional, Tuple

from anthropic import AsyncAnthropic

import config
from agents import structured_call
from agents.analysis_agent import analyze
from agents.report_agent import write_report
from agents.search_agent import search
from agents.synthesis_agent import synthesize
from models import AnalysisResult, ErrorContext, Subtopics

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

_DECOMPOSE_SYSTEM = (
    "You decompose a broad research topic into 4-6 focused, non-overlapping "
    "subtopics suitable for parallel research. Return short noun-phrase subtopics."
)


def _make_client() -> AsyncAnthropic:
    """Create the async Claude client (reads ANTHROPIC_API_KEY from the env).

    ``max_retries`` lets the SDK back off and retry the occasional 429 that slips
    past the client-side rate limiter at a window boundary.
    """
    return AsyncAnthropic(max_retries=4)


def _matches(subtopic: str, keys) -> bool:
    """True if any key appears (case-insensitively) inside the subtopic name.

    The live decomposer returns phrases like 'AI in music composition', so the
    demos target subtopics by substring (e.g. 'music') rather than exact match.
    """
    s = subtopic.lower()
    return any(k.lower() in s for k in keys)


async def decompose(client, topic: str) -> List[str]:
    """Break the topic into subtopics via a real claude-sonnet-4-6 call."""
    user = (
        f"Topic: {topic}\n\nList 4-6 focused subtopics. If the topic concerns AI in "
        "creative industries, be sure to cover visual art, music, writing, and film."
    )
    result = await structured_call(
        client, system=_DECOMPOSE_SYSTEM, user=user, output_format=Subtopics
    )
    return result.items


async def _pipeline(
    client, subtopic: str, inject: Optional[str], should_fail: bool
) -> AnalysisResult:
    """Search -> Analysis for one subtopic. Failures become structured errors."""
    print(f"  [search]   start  : {subtopic}")
    try:
        if should_fail:
            # Simulated source outage for this subtopic's SearchAgent.
            raise RuntimeError("simulated source outage")
        search_result = await search(client, subtopic, inject=inject)
        print(f"  [analysis] start  : {subtopic} "
              f"({len(search_result.findings)} findings)")
        analysis = await analyze(client, subtopic, search_result)
        print(f"  [done]     ok     : {subtopic}")
        return analysis
    except Exception as exc:  # never crash the whole run on one subtopic
        print(f"  [error]    gap    : {subtopic} -> {exc}")
        return AnalysisResult(
            status="error",
            subtopic=subtopic,
            error_context=ErrorContext(
                what_failed=str(exc),
                what_was_tried=f"SearchAgent simulated lookup for {subtopic!r}",
                partial_results=[],
            ),
        )


async def research(
    topic: str,
    *,
    report_name: str,
    fail_subtopics: FrozenSet[str] = frozenset(),
    inject: Optional[Dict[str, str]] = None,
) -> Dict:
    """Run the full multi-agent pipeline and save a report. Returns a summary dict."""
    inject = inject or {}
    client = _make_client()

    print(f"\n=== Coordinator: researching {topic!r}  [LIVE API • {config.MODEL}] ===")
    subtopics = await decompose(client, topic)

    # The 5 req/min tier can't sustain a 6-wide fan-out, so cap to 4 subtopics —
    # but always keep any subtopic a demo is targeting (the outage/conflict case).
    targeted = [s for s in subtopics if _matches(s, fail_subtopics) or _matches(s, inject)]
    others = [s for s in subtopics if s not in targeted]
    subtopics = (targeted + others)[:4]

    print(f"Decomposed into {len(subtopics)} subtopics: {', '.join(subtopics)}")
    print("Spawning specialist pipelines in parallel...")

    # Parallel fan-out: one Search->Analysis pipeline per subtopic. Each subtopic
    # is matched against the demo's fail/inject keys by substring.
    def _inject_for(s: str) -> Optional[str]:
        return next((v for k, v in inject.items() if k.lower() in s.lower()), None)

    results: List[AnalysisResult] = await asyncio.gather(
        *(
            _pipeline(client, s, _inject_for(s), _matches(s, fail_subtopics))
            for s in subtopics
        )
    )

    analyses = [a for a in results if a.status == "success"]
    gaps: List[Tuple[str, str]] = [
        (a.subtopic, a.error_context.what_failed if a.error_context else "unknown")
        for a in results
        if a.status == "error"
    ]

    print(f"Synthesizing {len(analyses)} successful subtopic(s)...")
    synthesis = await synthesize(client, analyses)
    if synthesis.conflicts:
        print(f"Detected {len(synthesis.conflicts)} conflict(s) -> [CONTESTED]")

    print("Writing final report...")
    report_md = await write_report(client, topic, analyses, synthesis, gaps)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # Name the report after its context (the demo scenario), not a timestamp.
    path = os.path.join(OUTPUT_DIR, f"{report_name}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(report_md)
    print(f"Saved report -> {path}")

    return {
        "path": path,
        "subtopics": subtopics,
        "gaps": gaps,
        "conflicts": synthesis.conflicts,
        "report": report_md,
    }
