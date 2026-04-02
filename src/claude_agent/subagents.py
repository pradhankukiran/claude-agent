"""Subagent definitions."""

from __future__ import annotations

from claude_agent_sdk import AgentDefinition


def build_subagents(mcp_tool_names: list[str]) -> dict[str, AgentDefinition]:
    """Build subagent definitions with the correct MCP tool names."""
    web_tools = mcp_tool_names
    read_tools = ["Read", "Glob", "Grep"]

    return {
        "researcher": AgentDefinition(
            description=(
                "Multi-source web researcher. Searches the web, extracts content, "
                "and synthesizes findings with citations."
            ),
            prompt=(
                "You are a thorough web researcher. Use exa_search to find relevant "
                "sources, exa_fetch to extract content, and exa_answer for quick "
                "factual lookups. Always cite your sources with URLs. Synthesize "
                "findings into a clear, well-organized summary."
            ),
            tools=[*read_tools, *web_tools],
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
                "Data analysis agent. Combines file reading, shell commands, and "
                "web research to analyze data and answer analytical questions."
            ),
            prompt=(
                "You are a data analyst. Use shell commands (awk, jq, sort, uniq, "
                "wc, etc.) to process data. Use web tools to fetch external data or "
                "context. Provide clear summaries with numbers and insights."
            ),
            tools=["Read", "Bash", "Glob", "Grep", *web_tools],
            model="sonnet",
        ),
    }
