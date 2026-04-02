"""Exa neural search — replaces WebSearch."""

from __future__ import annotations

import asyncio
from typing import Any

from claude_agent_sdk import tool

from ._clients import get_exa

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "The search query. Be descriptive and specific for best results.",
        },
        "num_results": {
            "type": "integer",
            "default": 5,
            "description": "Number of results to return (1-10).",
        },
        "include_text": {
            "type": "boolean",
            "default": True,
            "description": "Whether to include page text content in results.",
        },
        "max_characters": {
            "type": "integer",
            "default": 3000,
            "description": "Max characters of text content per result.",
        },
        "category": {
            "type": "string",
            "enum": [
                "news",
                "research paper",
                "tweet",
                "company",
                "github",
                "pdf",
                "personal site",
                "linkedin profile",
            ],
            "description": "Focus search on a specific content category.",
        },
        "include_domains": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Only include results from these domains.",
        },
        "start_published_date": {
            "type": "string",
            "description": "Only results published after this date (YYYY-MM-DD).",
        },
    },
    "required": ["query"],
}


def _format_results(response) -> str:
    """Format Exa search results as markdown."""
    if not response.results:
        return "No results found."

    parts = []
    for i, r in enumerate(response.results, 1):
        lines = [f"### {i}. {r.title or '(no title)'}"]
        lines.append(f"**URL**: {r.url}")
        if r.published_date:
            lines.append(f"**Published**: {r.published_date}")
        if hasattr(r, "text") and r.text:
            lines.append(f"\n{r.text}")
        parts.append("\n".join(lines))

    return "\n\n---\n\n".join(parts)


@tool(
    name="exa_search",
    description=(
        "Search the web using Exa's neural search engine. Returns relevant pages "
        "with titles, URLs, dates, and optionally extracted text content. Supports "
        "category filtering (news, research paper, tweet, company, github, etc.) "
        "and domain filtering. Use this instead of WebSearch."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True, "openWorldHint": True},
)
async def exa_search(params: dict[str, Any]) -> dict[str, Any]:
    try:
        kwargs: dict[str, Any] = {
            "query": params["query"],
            "num_results": params.get("num_results", 5),
        }

        if params.get("include_text", True):
            max_chars = params.get("max_characters", 3000)
            kwargs["contents"] = {"text": {"max_characters": max_chars}}

        if cat := params.get("category"):
            kwargs["category"] = cat
        if domains := params.get("include_domains"):
            kwargs["include_domains"] = domains
        if date := params.get("start_published_date"):
            kwargs["start_published_date"] = date

        exa = get_exa()
        response = await asyncio.to_thread(exa.search, **kwargs)
        text = _format_results(response)
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Search failed: {exc}"}],
            "isError": True,
        }
