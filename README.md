<div align="center">

# Claude Agent

**A general-purpose AI agent powered by Claude and the Agent SDK**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![Claude API](https://img.shields.io/badge/Claude-API-cc785c?style=flat&logo=anthropic&logoColor=white)](https://docs.anthropic.com)
[![Agent SDK](https://img.shields.io/badge/Agent_SDK-0.1.48+-8B5CF6?style=flat)](https://docs.anthropic.com/en/docs/claude-code/sdk)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-67%20passed-brightgreen?style=flat)](#testing)

A clone-and-run AI agent with web search, file processing, vision, audio transcription, precise math, and multi-agent orchestration — all from your terminal.

[Getting Started](#getting-started) · [Tools](#tools) · [Subagents](#subagents) · [GAIA Eval](#gaia-benchmark-evaluation) · [Architecture](#architecture)

</div>

---

## Features

- **Web Research** — Search, fetch, and synthesize information from the web via [Exa](https://exa.ai) with optional [Firecrawl](https://firecrawl.dev) fallback for JS-heavy pages
- **File Processing** — Read PDFs, Excel/CSV spreadsheets, Word documents, and PowerPoint presentations
- **Vision** — Analyze images, charts, diagrams, and screenshots using Claude's vision capabilities
- **Audio Transcription** — Convert speech to text locally using [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (no API key needed)
- **Precise Math** — Symbolic and numeric computation via [SymPy](https://sympy.org) — no more LLM arithmetic errors
- **File Downloads** — Fetch files from URLs for local processing
- **Multi-Agent System** — Specialized subagents for research, coding, analysis, fact-checking, and planning
- **Safety Hooks** — Dangerous command blocking and full audit logging
- **Interactive & One-Shot Modes** — REPL for conversation, one-shot for scripts and automation

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- [Anthropic API key](https://console.anthropic.com/)
- [Exa API key](https://exa.ai)

### Installation

```bash
git clone https://github.com/pradhankukiran/claude-agent.git
cd claude-agent
```

```bash
cp .env.example .env
# Edit .env with your API keys
```

```bash
uv sync
```

### Usage

**Interactive mode** — multi-turn conversation:

```bash
uv run agent
```

**One-shot mode** — single prompt, get an answer:

```bash
uv run agent "What were the key findings of the latest IPCC report?"
```

**With options:**

```bash
uv run agent --model opus --max-turns 100 --max-budget 10.0 --verbose "Analyze this dataset"
```

### Configuration

All configuration is via environment variables or `.env`:

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Your Anthropic API key |
| `EXA_API_KEY` | Yes | — | Your Exa API key |
| `FIRECRAWL_API_KEY` | No | — | Firecrawl API key (enables JS-rendered page fetching) |
| `CLAUDE_AGENT_MODEL` | No | — | Model override (e.g. `opus`, `sonnet`) |
| `CLAUDE_AGENT_MAX_TURNS` | No | `50` | Max agent turns per query (0 = unlimited) |
| `CLAUDE_AGENT_MAX_BUDGET` | No | `5.0` | Max USD spend per query (0 = unlimited) |

## Tools

The agent has 11 tools available via MCP, organized into three categories:

### Web Tools

| Tool | Description |
|---|---|
| `exa_search` | Neural web search with category and domain filters |
| `exa_fetch` | Extract clean text from URLs (cached, with retry) |
| `exa_answer` | Direct Q&A with source citations |
| `firecrawl_fetch` | JS-rendered page scraping (requires `FIRECRAWL_API_KEY`) |

### File & Data Tools

| Tool | Description |
|---|---|
| `download_file` | Download files from URLs to local disk (100 MB limit) |
| `read_pdf` | Extract text and tables from PDFs with page selection |
| `read_spreadsheet` | Read Excel (.xlsx/.xls) and CSV/TSV files |
| `read_document` | Extract text from Word (.docx) and PowerPoint (.pptx) |
| `describe_image` | Analyze images via Claude's vision (PNG, JPEG, GIF, WEBP) |
| `transcribe_audio` | Local speech-to-text (MP3, WAV, M4A) |

### Computation

| Tool | Description |
|---|---|
| `calculate` | Precise math via SymPy — arithmetic, calculus, algebra, and more |

The agent also has full access to Claude Code's built-in tools: `Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, and `Agent` (for subagent orchestration).

## Subagents

The orchestrator can delegate tasks to specialized subagents, each with a focused toolset:

| Agent | Purpose | Key Tools |
|---|---|---|
| **researcher** | Multi-source web research with file processing | Web + file tools |
| **coder** | Code writing, debugging, and testing | Read, Write, Edit, Bash |
| **reviewer** | Code review for quality, security, and style | Read-only + Bash |
| **analyst** | Data analysis with computation | File tools + calculate + Bash |
| **fact_checker** | Cross-reference claims across sources | Web tools + calculate |
| **planner** | Decompose complex tasks into steps | Read-only |

## GAIA Benchmark Evaluation

The repo includes a built-in evaluation harness for the [GAIA benchmark](https://huggingface.co/datasets/gaia-benchmark/GAIA):

```bash
# Run all validation tasks
uv run gaia-eval

# Filter by level
uv run gaia-eval --level 1

# Limit number of tasks
uv run gaia-eval --level 1 --limit 10

# Run a single task
uv run gaia-eval --task-id <task-id>

# Resume from a previous run
uv run gaia-eval --resume eval_results.jsonl

# Verbose output
uv run gaia-eval --level 1 --limit 5 --verbose
```

> **Note:** GAIA evaluation requires [dataset access](https://huggingface.co/datasets/gaia-benchmark/GAIA) and `huggingface-cli login`.

## Architecture

```
src/claude_agent/
├── main.py            # CLI entry point (one-shot + REPL)
├── agent.py           # Wires components into ClaudeAgentOptions
├── config.py          # Environment-based configuration
├── system_prompt.py   # System prompt with tool docs and workflows
├── subagents.py       # Subagent definitions and tool assignments
├── hooks.py           # Safety hooks (command blocking, audit log)
└── tools/
    ├── __init__.py        # Tool registry and MCP server creation
    ├── _clients.py        # Lazy client singletons and URL cache
    ├── _retry.py          # Tenacity-based retry for API calls
    ├── exa_search.py      # Web search
    ├── exa_fetch.py       # URL content extraction
    ├── exa_answer.py      # Direct Q&A
    ├── firecrawl_fetch.py # JS-rendered page fetch
    ├── download_file.py   # File downloader
    ├── read_pdf.py        # PDF text/table extraction
    ├── read_spreadsheet.py# Excel/CSV reader
    ├── read_document.py   # DOCX/PPTX reader
    ├── calculate.py       # SymPy math engine
    ├── describe_image.py  # Image analysis via vision
    └── transcribe.py      # Audio transcription

eval/
├── gaia.py            # GAIA benchmark runner
└── scorer.py          # Answer normalization and scoring
```

### How It Works

1. Tools are defined with the `@tool` decorator from the Agent SDK and served via an in-process MCP server
2. The orchestrator (Claude) selects tools and subagents based on the task
3. Safety hooks intercept dangerous commands before execution and log all tool use
4. Results are cached (URL fetches) and retried (transient API failures) automatically

## Testing

```bash
uv run pytest tests/ -v
```

```
67 passed
```

Tests cover configuration loading, all tool handlers (with mocks), cache behavior, scorer normalization, and Exa tool formatting.

## License

MIT

---

<div align="center">

Built with [Claude Agent SDK](https://docs.anthropic.com/en/docs/claude-code/sdk) by [Anthropic](https://anthropic.com)

</div>
