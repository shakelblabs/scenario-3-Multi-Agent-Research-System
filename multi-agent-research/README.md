Project made for assessment for BusinessLabs.org
**Student ID:** 2026-2407

# Multi-Agent Research System

A small multi-agent research pipeline built directly on the **Anthropic Python SDK**
(`anthropic`, calling the Claude API — not any "agent SDK" wrapper). A coordinator
decomposes a broad topic into subtopics, runs four specialist agents, and produces a
cited markdown report. It detects source conflicts and degrades gracefully when a
source goes down.

Every specialist is a **separate Claude API call** with its own system prompt and a
restricted context — the agents share no memory.

## Architecture

```
topic
  │
  ▼  Coordinator.decompose                 (1 call → 4+ subtopics)
[ visual art, music, writing, film ]
  │
  ▼  asyncio.gather  — parallel fan-out, one pipeline per subtopic
  ├── SearchAgent  → AnalysisAgent         (visual art)
  ├── SearchAgent  → AnalysisAgent         (music)
  ├── SearchAgent  → AnalysisAgent         (writing)
  └── SearchAgent  → AnalysisAgent         (film)
  │
  ▼  SynthesisAgent   (1 call: merge all + detect conflicts, keep BOTH values)
  ▼  ReportAgent      (1 call: cited markdown, [CONTESTED] tags, ⚠️ gap notes)
  ▼  output/report_<timestamp>.md
```

The four specialist **roles** are Search → Analysis → Synthesis → Report. The
"four parallel subagents" are the four per-subtopic **Search → Analysis** pipelines,
which run concurrently via `asyncio.gather()`. Synthesis and Report run once over the
collected results.

### Agents

| Agent | File | Responsibility |
|-------|------|----------------|
| Coordinator | `coordinator.py` | Decompose, fan out, collect, handle failures, save report |
| SearchAgent | `agents/search_agent.py` | Simulated web search → findings with source URLs + dates |
| AnalysisAgent | `agents/analysis_agent.py` | Extract key claims + evidence from one subtopic's findings |
| SynthesisAgent | `agents/synthesis_agent.py` | Merge subtopics, detect conflicts, keep both values |
| ReportAgent | `agents/report_agent.py` | Write the final cited markdown report |

Each agent returns a structured object validated against the Pydantic models in
`models.py`. Structured agents make a real `client.messages.create()` call with an
`output_config` JSON-schema constraint; the ReportAgent makes a plain
`client.messages.create()` call that returns markdown.

## Real API calls only (`claude-sonnet-4-6`)

There is **no mock mode**. Every agent issues a real `claude-sonnet-4-6` API call
through the Anthropic Python SDK (`anthropic.AsyncAnthropic`). The
`ANTHROPIC_API_KEY` is loaded from a local `.env` file via `python-dotenv`.

```
# .env
ANTHROPIC_API_KEY=sk-ant-...
```

## Setup & run

```bash
pip install -r requirements.txt   # anthropic, pydantic, python-dotenv (asyncio is stdlib)
python main.py
```

`python main.py` runs all three demo scenarios and writes one report per run into
`output/`.

## The three demos

1. **Baseline** — *"the impact of AI on creative industries"*. The report covers
   visual art, music, writing, **and** film.
2. **Source outage** — the `music` SearchAgent raises a simulated exception. The
   coordinator catches it, records a structured error, and the report still completes
   with a line: `⚠️ Gap: music could not be researched due to simulated source outage.`
3. **Conflicting sources** — two simulated sources disagree on AI adoption among music
   producers (**34%** vs **61%**). SynthesisAgent keeps both with attribution and the
   report flags it:
   `**[CONTESTED]** ... MusicTech Survey says 34% while SoundLab Report says 61%.`

## Error & conflict handling

- **Errors** — each subtopic pipeline is wrapped in `try/except`; a failure becomes a
  structured `AnalysisResult(status="error", error_context=...)`, never a crash. The
  coordinator turns it into a `⚠️ Gap` note in the report.
- **Conflicts** — the SynthesisAgent detects when two sources give different
  numbers/claims on the same topic and emits a `Conflict` keeping **both** values with
  sources, rendered as a `[CONTESTED]` callout.

## Files

```
config.py          MODEL (claude-sonnet-4-6), MAX_TOKENS; loads .env
models.py          Pydantic models (the structured-output contract)
coordinator.py     orchestration (decompose → gather → synthesize → report → save)
agents/            the four specialist agents + shared real-API helper
main.py            runs the three demos
.env               ANTHROPIC_API_KEY (loaded via python-dotenv)
output/            generated report_<timestamp>.md files
```

> All sources produced by this system are **simulated** — there is no real web access.
