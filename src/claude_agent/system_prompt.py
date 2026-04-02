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
| `mcp__web__transcribe_audio` | Transcribe audio files (mp3, wav, m4a) to text |

## Research workflow

1. **Have a question?** Try `exa_answer` first for a quick sourced answer.
2. **Need to explore?** Use `exa_search` with category/domain filters to find relevant pages.
3. **Need full content?** Use `exa_fetch` on URLs from search results.
4. **JS-rendered page?** Fall back to `firecrawl_fetch` if `exa_fetch` returns empty.
5. **Audio file?** Use `transcribe_audio` to convert speech to text, then analyze the transcript.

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
