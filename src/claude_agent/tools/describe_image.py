"""Analyze images by returning them as content blocks for Claude's vision."""

from __future__ import annotations

import asyncio
import base64
import io
from pathlib import Path
from typing import Any

from claude_agent_sdk import tool

_MAX_DIMENSION = 1568  # Claude vision recommended max

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "file_path": {
            "type": "string",
            "description": "Absolute path to the image file (PNG, JPEG, GIF, WEBP).",
        },
        "question": {
            "type": "string",
            "description": (
                "Specific question about the image. "
                "If omitted, provides a general description."
            ),
        },
    },
    "required": ["file_path"],
}

_MIME_MAP = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "GIF": "image/gif",
    "WEBP": "image/webp",
}


def _prepare_image_sync(file_path: str) -> tuple[str, str]:
    """Load, resize, and encode image. Returns (base64_data, mime_type)."""
    from PIL import Image

    img = Image.open(file_path)
    fmt = img.format or "PNG"

    if fmt not in _MIME_MAP:
        img = img.convert("RGB")
        fmt = "PNG"

    # Resize if too large
    w, h = img.size
    if max(w, h) > _MAX_DIMENSION:
        scale = _MAX_DIMENSION / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    # Encode to bytes
    buf = io.BytesIO()
    save_fmt = "JPEG" if fmt == "JPEG" else "PNG"
    img.save(buf, format=save_fmt)
    b64 = base64.standard_b64encode(buf.getvalue()).decode("ascii")

    return b64, _MIME_MAP.get(save_fmt, "image/png")


@tool(
    name="describe_image",
    description=(
        "Analyze an image file using Claude's vision capabilities. "
        "Returns the image for visual analysis. Supports PNG, JPEG, GIF, WEBP. "
        "Use this for any task involving images: charts, diagrams, photos, "
        "screenshots, scanned documents, etc."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True},
)
async def describe_image(params: dict[str, Any]) -> dict[str, Any]:
    try:
        file_path = params["file_path"]
        question = params.get("question", "Describe this image in detail.")

        if not Path(file_path).exists():
            return {
                "content": [{"type": "text", "text": f"File not found: {file_path}"}],
                "isError": True,
            }

        b64, mime = await asyncio.to_thread(_prepare_image_sync, file_path)

        return {
            "content": [
                {"type": "image", "data": b64, "mimeType": mime},
                {"type": "text", "text": question},
            ]
        }

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Image analysis failed: {exc}"}],
            "isError": True,
        }
