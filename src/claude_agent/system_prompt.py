"""System prompt construction."""

from __future__ import annotations

from datetime import date

INSTRUCTIONS = """\

# Web Tools

You have access to Exa-powered web tools via the `mcp__web__*` namespace. These \
replace the built-in WebSearch and WebFetch tools (which are disabled).

| Tool | When to use |
|---|---|
| `mcp__web__exa_search` | General web search — news, papers, code, companies |
| `mcp__web__exa_fetch` | Extract clean text from known URLs |
| `mcp__web__exa_answer` | Direct factual Q&A with source citations |
| `mcp__web__firecrawl_fetch` | Fallback for JS-heavy pages that exa_fetch can't handle |
| `mcp__web__download_file` | Download files from URLs to local disk |
| `mcp__web__read_pdf` | Extract text and tables from PDF files |
| `mcp__web__read_spreadsheet` | Read Excel/CSV files as formatted tables |
| `mcp__web__read_document` | Extract text from .docx and .pptx files |
| `mcp__web__calculate` | Precise math with sympy (never do arithmetic in your head) |
| `mcp__web__describe_image` | Analyze images — charts, diagrams, photos, screenshots |
| `mcp__web__transcribe_audio` | Transcribe audio files (mp3, wav, m4a) to text |

## Research workflow

1. **Have a question?** Try `exa_answer` first for a quick sourced answer.
2. **Need to explore?** Use `exa_search` with category/domain filters to find relevant pages.
3. **Need full content?** Use `exa_fetch` on URLs from search results.
4. **JS-rendered page?** Fall back to `firecrawl_fetch` if `exa_fetch` returns empty.
5. **Audio file?** Use `transcribe_audio` to convert speech to text, then analyze the transcript.

## Document & data workflow

1. **File linked in task?** Use `download_file` to save it locally first.
2. **PDF?** Use `read_pdf`. Enable `extract_tables` for tabular data.
3. **Spreadsheet (.xlsx, .csv)?** Use `read_spreadsheet`. Specify `sheet_name` if multi-sheet.
4. **Word/PowerPoint?** Use `read_document` to extract text content.
5. **Image?** Use `describe_image` to analyze visual content (charts, diagrams, photos).
6. **Need precise math?** Use `calculate` with sympy expressions. Never do arithmetic mentally.

## CLI tool preferences

When running shell commands, prefer these modern alternatives:
- `fd` over `find`, `rg` over `grep`, `bat` over `cat`
- `eza` for directory listings, `delta` for git diffs
- `jq` for JSON, `yq` for YAML/TOML, `sd` for search/replace

# Current date

Today is {date}.
"""


def build_system_prompt() -> dict:
    """Build system prompt using Claude Code preset with appended instructions."""
    return {
        "type": "preset",
        "preset": "claude_code",
        "append": INSTRUCTIONS.format(date=date.today().isoformat()),
    }
