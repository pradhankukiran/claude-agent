"""Extract text from Word and PowerPoint documents."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from claude_agent_sdk import tool

_MAX_CHARS = 50_000

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "file_path": {
            "type": "string",
            "description": "Absolute path to the document (.docx or .pptx).",
        },
    },
    "required": ["file_path"],
}


def _read_docx(file_path: str) -> str:
    """Extract text from a .docx file."""
    from docx import Document

    doc = Document(file_path)
    parts = []

    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text)

    for table in doc.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append("| " + " | ".join(cells) + " |")
        if rows:
            header_sep = "| " + " | ".join("---" for _ in table.rows[0].cells) + " |"
            rows.insert(1, header_sep)
            parts.append("\n".join(rows))

    return "\n\n".join(parts)


def _read_pptx(file_path: str) -> str:
    """Extract text from a .pptx file."""
    from pptx import Presentation

    prs = Presentation(file_path)
    parts = []

    for i, slide in enumerate(prs.slides, 1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    if para.text.strip():
                        texts.append(para.text)
        if texts:
            parts.append(f"## Slide {i}\n" + "\n".join(texts))

    return "\n\n".join(parts)


def _read_sync(file_path: str) -> str:
    ext = Path(file_path).suffix.lower()

    if ext == ".docx":
        text = _read_docx(file_path)
    elif ext == ".pptx":
        text = _read_pptx(file_path)
    else:
        raise ValueError(f"Unsupported format: {ext}. Use .docx or .pptx")

    if len(text) > _MAX_CHARS:
        text = text[:_MAX_CHARS] + "\n\n[... truncated]"
    return text or "(no text extracted)"


@tool(
    name="read_document",
    description=(
        "Extract text content from Word (.docx) or PowerPoint (.pptx) files. "
        "Returns structured text including tables (for Word) and slide-by-slide "
        "content (for PowerPoint)."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True},
)
async def read_document(params: dict[str, Any]) -> dict[str, Any]:
    try:
        text = await asyncio.to_thread(_read_sync, params["file_path"])
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Document read failed: {exc}"}],
            "isError": True,
        }
