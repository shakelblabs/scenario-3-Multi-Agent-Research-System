"""Specialist agents. Each is a separate, isolated real Claude API call.

This package root holds the one piece of shared plumbing every structured agent
reuses: ``structured_call`` — a single ``client.messages.create()`` request
constrained to a Pydantic model's JSON schema, returning the validated model.
No shared mutable state is passed between agents — each receives only the
context it needs.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, List, Type, TypeVar

from pydantic import BaseModel

import config

T = TypeVar("T", bound=BaseModel)

# --- Global rate limiter -----------------------------------------------------
# The API key's tier allows only 5 requests/minute for claude-sonnet-4-6, while
# the coordinator fans out many agents in parallel. This sliding-window limiter
# is shared by every agent so the whole system stays under the cap (otherwise
# most calls would 429). 61s window gives a small safety margin over 60s.
_RATE_MAX = 5
_RATE_WINDOW = 61.0
_rate_lock = asyncio.Lock()
_rate_starts: List[float] = []


async def respect_rate_limit() -> None:
    """Block until issuing one more request keeps us within 5 requests/minute."""
    async with _rate_lock:
        now = time.monotonic()
        cutoff = now - _RATE_WINDOW
        while _rate_starts and _rate_starts[0] < cutoff:
            _rate_starts.pop(0)
        if len(_rate_starts) >= _RATE_MAX:
            wait = _rate_starts[0] + _RATE_WINDOW - now
            if wait > 0:
                await asyncio.sleep(wait)
            now = time.monotonic()
            cutoff = now - _RATE_WINDOW
            while _rate_starts and _rate_starts[0] < cutoff:
                _rate_starts.pop(0)
        _rate_starts.append(time.monotonic())


def _strict_schema(model: Type[BaseModel]) -> dict:
    """Turn a Pydantic model into a strict JSON schema the API will accept.

    Structured outputs require every object to set ``additionalProperties: false``
    and list all of its properties as ``required``; ``default`` keys are dropped.
    """
    schema = model.model_json_schema()

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            node.pop("default", None)
            if node.get("type") == "object" and "properties" in node:
                node["additionalProperties"] = False
                node["required"] = list(node["properties"].keys())
            for value in node.values():
                _walk(value)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(schema)
    return schema


async def structured_call(
    client: Any,
    *,
    system: str,
    user: str,
    output_format: Type[T],
) -> T:
    """Issue one real ``claude-sonnet-4-6`` call and validate the JSON result.

    Uses ``client.messages.create()`` with an ``output_config`` JSON-schema
    constraint so the model is forced to return JSON matching ``output_format``.
    """
    await respect_rate_limit()
    response = await client.messages.create(
        model=config.MODEL,
        max_tokens=config.MAX_TOKENS,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={
            "format": {
                "type": "json_schema",
                "schema": _strict_schema(output_format),
            }
        },
    )
    text = next(b.text for b in response.content if b.type == "text")
    return output_format.model_validate_json(text)


def findings_to_text(findings: List[BaseModel], header: str = "Findings") -> str:
    """Render a list of findings/claims as plain text for an agent prompt."""
    lines = [f"{header}:"]
    for i, f in enumerate(findings, 1):
        d = f.model_dump()
        claim = d.get("claim", "")
        src = d.get("source_name", "")
        date = d.get("publication_date", "")
        url = d.get("source_url", "")
        excerpt = d.get("evidence_excerpt", "")
        lines.append(f"{i}. {claim}")
        if excerpt:
            lines.append(f"   evidence: {excerpt}")
        if src:
            lines.append(f"   source: {src} ({date}) {url}")
    return "\n".join(lines)


__all__ = ["structured_call", "findings_to_text", "respect_rate_limit", "config"]
