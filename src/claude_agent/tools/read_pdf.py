"""Extract text and tables from PDF files."""

from __future__ import annotations

import asyncio
from typing import Any

from claude_agent_sdk import tool

_MAX_CHARS = 50_000

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "file_path": {
            "type": "string",
            "description": "Absolute path to the PDF file.",
        },
        "pages": {
            "type": "string",
            "description": "Page range to extract, e.g. '1-5', '3', '1,3,5'. All pages if omitted.",
        },
        "extract_tables": {
            "type": "boolean",
            "default": False,
            "description": "Also extract tables as markdown.",
        },
    },
    "required": ["file_path"],
}


def _parse_pages(spec: str, total: int) -> list[int]:
    """Parse a page spec like '1-5', '3', '1,3,5' into zero-based indices."""
    indices = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            start = max(1, int(start))
            end = min(total, int(end))
            indices.extend(range(start - 1, end))
        else:
            idx = int(part) - 1
            if 0 <= idx < total:
                indices.append(idx)
    return sorted(set(indices))


def _format_table(table: list[list[str | None]]) -> str:
    """Format a pdfplumber table as markdown."""
    if not table or not table[0]:
        return ""
    rows = [[str(cell or "") for cell in row] for row in table]
    header = "| " + " | ".join(rows[0]) + " |"
    sep = "| " + " | ".join("---" for _ in rows[0]) + " |"
    body = "\n".join("| " + " | ".join(row) + " |" for row in rows[1:])
    return f"{header}\n{sep}\n{body}"


def _extract_sync(file_path: str, pages_spec: str | None, extract_tables: bool) -> str:
    """Extract text from PDF synchronously."""
    import pdfplumber

    parts = []
    with pdfplumber.open(file_path) as pdf:
        total = len(pdf.pages)
        indices = _parse_pages(pages_spec, total) if pages_spec else range(total)

        for i in indices:
            page = pdf.pages[i]
            text = page.extract_text() or ""
            section = f"--- Page {i + 1}/{total} ---\n{text}"

            if extract_tables:
                tables = page.extract_tables()
                for j, table in enumerate(tables):
                    md = _format_table(table)
                    if md:
                        section += f"\n\n**Table {j + 1}:**\n{md}"

            parts.append(section)

    combined = "\n\n".join(parts)
    if len(combined) > _MAX_CHARS:
        combined = combined[:_MAX_CHARS] + "\n\n[... truncated]"
    return combined or "(no text extracted — PDF may be image-only)"


@tool(
    name="read_pdf",
    description=(
        "Extract text and optionally tables from a PDF file. "
        "Supports page range selection. Returns structured text content."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True},
)
async def read_pdf(params: dict[str, Any]) -> dict[str, Any]:
    try:
        text = await asyncio.to_thread(
            _extract_sync,
            params["file_path"],
            params.get("pages"),
            params.get("extract_tables", False),
        )
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"PDF read failed: {exc}"}],
            "isError": True,
        }
