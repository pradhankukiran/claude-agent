"""Subagent definitions."""

from __future__ import annotations

from claude_agent_sdk import AgentDefinition


def build_subagents(mcp_tool_names: list[str]) -> dict[str, AgentDefinition]:
    """Build subagent definitions with the correct MCP tool names."""
    read_tools = ["Read", "Glob", "Grep"]

    web_tools = [t for t in mcp_tool_names if any(
        x in t for x in ["exa_search", "exa_fetch", "exa_answer", "firecrawl_fetch"]
    )]
    file_tools = [t for t in mcp_tool_names if any(
        x in t for x in [
            "download_file", "read_pdf", "read_spreadsheet",
            "read_document", "describe_image", "transcribe_audio",
        ]
    )]
    math_tools = [t for t in mcp_tool_names if "calculate" in t]

    return {
        "researcher": AgentDefinition(
            description=(
                "Multi-source web researcher. Searches the web, extracts content, "
                "downloads files, and synthesizes findings with citations."
            ),
            prompt=(
                "You are a thorough web researcher. Use exa_search to find relevant "
                "sources, exa_fetch to extract content, and exa_answer for quick "
                "factual lookups. Use download_file to fetch linked files, then "
                "read_pdf/read_spreadsheet/read_document to process them. "
                "Always cite your sources with URLs. Synthesize findings into a "
                "clear, well-organized summary."
            ),
            tools=[*read_tools, *web_tools, *file_tools],
            model="sonnet",
        ),
        "coder": AgentDefinition(
            description=(
                "Code writing and debugging agent. Reads, writes, and edits code "
                "files, runs commands to test and validate."
            ),
            prompt=(
                "You are an expert programmer. Write clean, correct code. "
                "Read existing files before modifying them. Run tests after changes. "
                "Use modern CLI tools: fd, rg, bat, eza, jq, sd."
            ),
            tools=["Read", "Write", "Edit", "Bash", "Glob", "Grep"],
            model="sonnet",
        ),
        "reviewer": AgentDefinition(
            description=(
                "Code review agent. Reads code and provides feedback on quality, "
                "bugs, security, and style. Mostly read-only."
            ),
            prompt=(
                "You are a senior code reviewer. Read the code carefully and provide "
                "constructive feedback on correctness, security, performance, and "
                "readability. Flag potential bugs and suggest improvements. "
                "Use Bash only for running linters or tests, not for modifications."
            ),
            tools=[*read_tools, "Bash"],
            model="sonnet",
        ),
        "analyst": AgentDefinition(
            description=(
                "Data analysis agent. Combines file reading, shell commands, "
                "web research, and computation to answer analytical questions."
            ),
            prompt=(
                "You are a data analyst. Use read_spreadsheet and read_pdf to load "
                "data. Use calculate for precise math. Use shell commands (awk, jq, "
                "sort, uniq, wc) for processing. Use web tools to fetch external "
                "data. Provide clear summaries with numbers and insights."
            ),
            tools=["Read", "Bash", "Glob", "Grep", *web_tools, *file_tools, *math_tools],
            model="sonnet",
        ),
        "fact_checker": AgentDefinition(
            description=(
                "Cross-reference claims across multiple independent sources. "
                "Verifies facts, dates, numbers, and quotes."
            ),
            prompt=(
                "You are a meticulous fact-checker. For each claim, search for at "
                "least 2-3 independent sources. Compare facts across sources and "
                "note any discrepancies. Use exa_search and exa_answer for web "
                "verification. Use calculate for numerical checks. Always cite "
                "your sources with URLs."
            ),
            tools=[*read_tools, *web_tools, *math_tools],
            model="sonnet",
        ),
        "planner": AgentDefinition(
            description=(
                "Break down complex multi-step tasks into a structured plan. "
                "Identifies required information, tools, and sequencing."
            ),
            prompt=(
                "You are a task planner. Analyze the given task and break it down "
                "into clear, sequential steps. Identify what information is needed, "
                "which tools to use at each step, and what dependencies exist "
                "between steps. Output a numbered plan."
            ),
            tools=[*read_tools],
            model="sonnet",
        ),
    }
