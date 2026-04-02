"""Read Excel and CSV files as formatted tables."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from claude_agent_sdk import tool

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "file_path": {
            "type": "string",
            "description": "Absolute path to the file (.xlsx, .xls, .csv, .tsv).",
        },
        "sheet_name": {
            "type": "string",
            "description": "Sheet name for Excel files. First sheet if omitted.",
        },
        "max_rows": {
            "type": "integer",
            "default": 100,
            "description": "Maximum rows to return. Use 0 for all rows.",
        },
    },
    "required": ["file_path"],
}


def _read_sync(file_path: str, sheet_name: str | None, max_rows: int) -> str:
    """Read spreadsheet synchronously."""
    import pandas as pd

    ext = Path(file_path).suffix.lower()

    if ext in (".csv", ".tsv"):
        sep = "\t" if ext == ".tsv" else ","
        df = pd.read_csv(file_path, sep=sep)
    elif ext in (".xlsx", ".xls"):
        kwargs: dict[str, Any] = {}
        if sheet_name:
            kwargs["sheet_name"] = sheet_name
        df = pd.read_excel(file_path, **kwargs)
    else:
        raise ValueError(f"Unsupported format: {ext}. Use .csv, .tsv, .xlsx, or .xls")

    total_rows, total_cols = df.shape
    header = f"**Shape:** {total_rows} rows x {total_cols} columns"

    if max_rows and total_rows > max_rows:
        df = df.head(max_rows)
        header += f" (showing first {max_rows})"

    table = df.to_string()
    return f"{header}\n\n```\n{table}\n```"


@tool(
    name="read_spreadsheet",
    description=(
        "Read an Excel (.xlsx, .xls) or CSV/TSV file and return its contents "
        "as a formatted table. Supports sheet selection and row limits."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True},
)
async def read_spreadsheet(params: dict[str, Any]) -> dict[str, Any]:
    try:
        text = await asyncio.to_thread(
            _read_sync,
            params["file_path"],
            params.get("sheet_name"),
            params.get("max_rows", 100),
        )
        return {"content": [{"type": "text", "text": text}]}

    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Spreadsheet read failed: {exc}"}],
            "isError": True,
        }
