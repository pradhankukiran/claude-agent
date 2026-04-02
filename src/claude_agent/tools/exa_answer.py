"""Exa /answer endpoint — direct Q&A with citations."""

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
            "description": "The question to answer with web sources.",
        },
        "system_prompt": {
            "type": "string",
            "description": "Optional system prompt to guide the answer style.",
        },
    },
    "required": ["query"],
}


def _format_answer(response) -> str:
    """Format Exa answer response as markdown."""
    parts = [response.answer]

    if response.citations:
        parts.append("\n\n### Sources")
        for i, c in enumerate(response.citations, 1):
            title = c.title or c.url
            parts.append(f"{i}. [{title}]({c.url})")

    return "\n".join(parts)


@tool(
    name="exa_answer",
    description=(
        "Get a direct answer to a question using Exa's answer API, which searches "
        "the web and synthesizes an answer with citations. Best for factual questions "
        "where you want a sourced answer rather than raw search results."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True, "openWorldHint": True},
)
async def exa_answer(params: dict[str, Any]) -> dict[str, Any]:
    try:
        exa = get_exa()
        kwargs: dict[str, Any] = {"query": params["query"], "text": True}
        if sp := params.get("system_prompt"):
            kwargs["system_prompt"] = sp

        response = await asyncio.to_thread(exa.answer, **kwargs)
        text = _format_answer(response)
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Answer failed: {exc}"}],
            "isError": True,
        }
