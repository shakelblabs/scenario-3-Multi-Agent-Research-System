"""Entry point — runs the three demonstration scenarios.

Run with:  python main.py

Every agent makes a real ``claude-sonnet-4-6`` API call. The ANTHROPIC_API_KEY
is loaded from the local ``.env`` file (see config.py / python-dotenv).
"""

from __future__ import annotations

import asyncio
import sys

import config
from coordinator import research

# Ensure the exact prompt strings (incl. the em dash) render correctly on any
# console for the walkthrough video, regardless of the platform default encoding.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

TOPIC = "the impact of AI on creative industries"


def _banner(title: str, user_prompt: str) -> None:
    print("\n" + "#" * 72)
    print(f"# {title}")
    print("#" * 72)
    print(f'User Prompt: "{user_prompt}"')


def _summarize(result: dict) -> None:
    print("\n--- summary ---")
    print(f"subtopics : {', '.join(result['subtopics'])}")
    if result["gaps"]:
        for sub, reason in result["gaps"]:
            print(f"gap       : {sub} ({reason})")
    else:
        print("gap       : none")
    if result["conflicts"]:
        for c in result["conflicts"]:
            print(
                f"contested : {c.topic} -> {c.source_a} {c.value_a} "
                f"vs {c.source_b} {c.value_b}"
            )
    else:
        print("contested : none")


async def main() -> None:
    print(f"Multi-Agent Research System  (LIVE API • model={config.MODEL})")

    # Prompt 1 — baseline: must cover visual art, music, writing, and film.
    _banner(
        "Prompt 1: Research the impact of AI on creative industries",
        "Research the impact of AI on creative industries.",
    )
    r1 = await research(TOPIC, report_name="demo1_all_subtopics")
    _summarize(r1)

    # Prompt 2 — simulated source outage for the 'music' subtopic.
    _banner(
        "Prompt 2: Simulated source outage for the 'music' subtopic",
        "Simulate a source outage — confirm the coordinator notes the gap "
        "instead of crashing.",
    )
    r2 = await research(
        TOPIC, report_name="demo2_source_outage", fail_subtopics=frozenset({"music"})
    )
    _summarize(r2)

    # Prompt 3 — two sources disagree on AI adoption in music (34% vs 61%).
    _banner(
        "Prompt 3: Conflicting AI adoption stats in music (34% vs 61%)",
        "Two sources disagree on AI adoption rates in music. Show both numbers "
        "with citations and mark the conflict.",
    )
    r3 = await research(
        TOPIC, report_name="demo3_conflict_contested", inject={"music": "conflict"}
    )
    _summarize(r3)

    print("\nAll demos complete. Reports written to ./output/")


if __name__ == "__main__":
    asyncio.run(main())
