"""Agent assembly — wires all components into ClaudeAgentOptions."""

from __future__ import annotations

from claude_agent_sdk import ClaudeAgentOptions

from .config import Config
from .hooks import build_hooks
from .subagents import build_subagents
from .system_prompt import build_system_prompt
from .tools import build_mcp_server, get_tool_names


def build_options(config: Config) -> ClaudeAgentOptions:
    """Assemble ClaudeAgentOptions from all components."""
    mcp_server = build_mcp_server(config)
    mcp_tool_names = get_tool_names(config)

    env = {
        "ANTHROPIC_API_KEY": config.anthropic_api_key,
        "EXA_API_KEY": config.exa_api_key,
    }
    if config.firecrawl_api_key:
        env["FIRECRAWL_API_KEY"] = config.firecrawl_api_key

    return ClaudeAgentOptions(
        model=config.model,
        max_turns=config.max_turns,
        max_budget_usd=config.max_budget,
        system_prompt=build_system_prompt(),
        mcp_servers={"web": mcp_server},
        allowed_tools=[
            "Read",
            "Write",
            "Edit",
            "Bash",
            "Glob",
            "Grep",
            "Agent",
            *mcp_tool_names,
        ],
        disallowed_tools=["WebSearch", "WebFetch"],
        permission_mode="acceptEdits",
        thinking={"type": "enabled", "budget_tokens": 128000},
        env=env,
        agents=build_subagents(mcp_tool_names),
        hooks=build_hooks(),
        setting_sources=["project"],
    )
