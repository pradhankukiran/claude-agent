"""Exa content extraction — replaces WebFetch."""

from __future__ import annotations

import asyncio
from typing import Any

from claude_agent_sdk import tool

from ._clients import get_cached, get_exa, set_cached
from ._retry import api_retry

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "urls": {
            "type": "array",
            "items": {"type": "string"},
            "description": "URLs to extract content from.",
        },
        "max_characters": {
            "type": "integer",
            "default": 5000,
            "description": "Max characters of text content per URL.",
        },
    },
    "required": ["urls"],
}


def _format_contents(response) -> str:
    """Format Exa get_contents results as markdown."""
    if not response.results:
        return "No content extracted."

    parts = []
    for r in response.results:
        lines = [f"## {r.title or r.url}"]
        lines.append(f"**URL**: {r.url}")
        if r.published_date:
            lines.append(f"**Published**: {r.published_date}")
        if hasattr(r, "text") and r.text:
            lines.append(f"\n{r.text}")
        parts.append("\n".join(lines))

    return "\n\n---\n\n".join(parts)


@tool(
    name="exa_fetch",
    description=(
        "Extract clean text content from one or more URLs using Exa. "
        "Returns structured content with titles, dates, and text. "
        "Use this instead of WebFetch for content extraction."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True, "openWorldHint": True},
)
async def exa_fetch(params: dict[str, Any]) -> dict[str, Any]:
    try:
        urls = params["urls"]
        cache_key = ",".join(sorted(urls))
        cached = get_cached(cache_key)
        if cached:
            return {"content": [{"type": "text", "text": cached}]}

        exa = get_exa()
        max_chars = params.get("max_characters", 5000)

        @api_retry
        def _fetch():
            return exa.get_contents(urls, text={"max_characters": max_chars})

        response = await asyncio.to_thread(_fetch)
        text = _format_contents(response)
        set_cached(cache_key, text)
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Fetch failed: {exc}"}],
            "isError": True,
        }
