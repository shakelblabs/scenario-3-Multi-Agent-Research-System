"""Pydantic models defining the structured-output contract for every agent.

Each specialist agent returns one of these models. They are produced by a real
``client.messages.create(..., output_config={"format": {"type": "json_schema",
...}})`` call whose JSON response is validated against these schemas.

Optional fields carry defaults so the structured-output schema stays valid and
so a successful result can simply omit ``error_context``.
"""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Finding(BaseModel):
    """A single piece of (simulated) evidence with full attribution."""

    claim: str
    evidence_excerpt: str
    source_name: str
    source_url: str
    publication_date: str


class Conflict(BaseModel):
    """Two sources disagreeing on the same topic. BOTH values are kept."""

    topic: str
    value_a: str
    source_a: str
    value_b: str
    source_b: str


class ErrorContext(BaseModel):
    """Structured detail attached to a failed agent run (never a crash)."""

    what_failed: str
    what_was_tried: str
    partial_results: List[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    """Output of the SearchAgent for one subtopic."""

    status: Literal["success", "error"]
    subtopic: str
    findings: List[Finding] = Field(default_factory=list)
    conflicts: List[Conflict] = Field(default_factory=list)
    error_context: Optional[ErrorContext] = None


class AnalysisResult(BaseModel):
    """Output of the AnalysisAgent for one subtopic."""

    status: Literal["success", "error"]
    subtopic: str
    key_claims: List[Finding] = Field(default_factory=list)
    error_context: Optional[ErrorContext] = None


class SynthesisResult(BaseModel):
    """Merged view across all subtopics, with conflicts detected."""

    status: Literal["success", "error"]
    findings: List[Finding] = Field(default_factory=list)
    conflicts: List[Conflict] = Field(default_factory=list)


class Subtopics(BaseModel):
    """Decomposition of a broad topic into focused subtopics."""

    items: List[str]
