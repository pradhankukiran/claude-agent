"""Download files from URLs to local disk."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from claude_agent_sdk import tool

from ._clients import get_httpx
from ._retry import api_retry

_DOWNLOAD_DIR = Path("/tmp/claude_agent_downloads")
_MAX_SIZE = 100 * 1024 * 1024  # 100 MB

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "url": {
            "type": "string",
            "description": "URL of the file to download.",
        },
        "filename": {
            "type": "string",
            "description": "Override filename. Auto-detected from URL if omitted.",
        },
    },
    "required": ["url"],
}


def _detect_filename(url: str, response) -> str:
    """Extract filename from Content-Disposition header or URL path."""
    cd = response.headers.get("content-disposition", "")
    if "filename=" in cd:
        parts = cd.split("filename=", 1)[1].strip().strip('"').strip("'")
        if parts:
            return Path(parts).name

    path = urlparse(url).path
    name = unquote(Path(path).name)
    return name if name and "." in name else "downloaded_file"


def _download_sync(url: str, filename: str | None) -> str:
    """Download file with streaming and size limit."""
    _DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    client = get_httpx()

    @api_retry
    def _get():
        return client.get(url)

    response = _get()
    response.raise_for_status()

    content_length = response.headers.get("content-length")
    if content_length and int(content_length) > _MAX_SIZE:
        raise ValueError(f"File too large: {int(content_length)} bytes (max {_MAX_SIZE})")

    if len(response.content) > _MAX_SIZE:
        raise ValueError(f"File too large: {len(response.content)} bytes (max {_MAX_SIZE})")

    name = filename or _detect_filename(url, response)
    dest = _DOWNLOAD_DIR / name

    # Avoid overwrites
    if dest.exists():
        stem, suffix = dest.stem, dest.suffix
        counter = 1
        while dest.exists():
            dest = _DOWNLOAD_DIR / f"{stem}_{counter}{suffix}"
            counter += 1

    dest.write_bytes(response.content)
    return str(dest)


@tool(
    name="download_file",
    description=(
        "Download a file from a URL and save it locally. Returns the local file path. "
        "Use this to fetch PDFs, images, spreadsheets, or other files before processing "
        "them with read_pdf, read_spreadsheet, read_document, or describe_image."
    ),
    input_schema=_SCHEMA,
    annotations={"openWorldHint": True},
)
async def download_file(params: dict[str, Any]) -> dict[str, Any]:
    try:
        path = await asyncio.to_thread(
            _download_sync,
            params["url"],
            params.get("filename"),
        )
        return {"content": [{"type": "text", "text": f"Downloaded to: {path}"}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Download failed: {exc}"}],
            "isError": True,
        }
