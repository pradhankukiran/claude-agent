"""Firecrawl JS-rendered page fetch — optional fallback."""

from __future__ import annotations

import asyncio
from typing import Any

from claude_agent_sdk import tool

from ._clients import get_cached, get_firecrawl, set_cached
from ._retry import api_retry

_MAX_OUTPUT = 15_000

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "url": {
            "type": "string",
            "description": "URL to scrape (supports JS-rendered pages).",
        },
    },
    "required": ["url"],
}


@tool(
    name="firecrawl_fetch",
    description=(
        "Scrape a JS-rendered web page using Firecrawl and return its content as "
        "markdown. Use this as a fallback when exa_fetch cannot extract content "
        "from pages that require JavaScript rendering."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True, "openWorldHint": True},
)
async def firecrawl_fetch(params: dict[str, Any]) -> dict[str, Any]:
    try:
        url = params["url"]
        cached = get_cached(url)
        if cached:
            return {"content": [{"type": "text", "text": cached}]}

        fc = get_firecrawl()

        @api_retry
        def _scrape():
            return fc.scrape_url(url, formats=["markdown"])

        result = await asyncio.to_thread(_scrape)
        md = result.get("markdown", "") or ""
        if len(md) > _MAX_OUTPUT:
            md = md[:_MAX_OUTPUT] + "\n\n[... truncated]"
        text = md or "(no content)"
        set_cached(url, text)
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Firecrawl fetch failed: {exc}"}],
            "isError": True,
        }
