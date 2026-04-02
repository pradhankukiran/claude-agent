"""Tool registry and MCP server creation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from claude_agent_sdk import create_sdk_mcp_server

from .calculate import calculate
from .describe_image import describe_image
from .download_file import download_file
from .exa_answer import exa_answer
from .exa_fetch import exa_fetch
from .exa_search import exa_search
from .read_document import read_document
from .read_pdf import read_pdf
from .read_spreadsheet import read_spreadsheet
from .transcribe import transcribe_audio

if TYPE_CHECKING:
    from claude_agent.config import Config

SERVER_NAME = "web"


def build_mcp_server(config: Config) -> dict:
    """Build the MCP server config with all registered tools."""
    tools = [
        exa_search, exa_fetch, exa_answer, transcribe_audio,
        download_file, read_pdf, read_spreadsheet, read_document,
        calculate, describe_image,
    ]

    if config.firecrawl_api_key:
        from .firecrawl_fetch import firecrawl_fetch

        tools.append(firecrawl_fetch)

    return create_sdk_mcp_server(name=SERVER_NAME, version="0.1.0", tools=tools)


def get_tool_names(config: Config) -> list[str]:
    """Return the fully-qualified MCP tool names."""
    names = [
        f"mcp__{SERVER_NAME}__exa_search",
        f"mcp__{SERVER_NAME}__exa_fetch",
        f"mcp__{SERVER_NAME}__exa_answer",
        f"mcp__{SERVER_NAME}__transcribe_audio",
        f"mcp__{SERVER_NAME}__download_file",
        f"mcp__{SERVER_NAME}__read_pdf",
        f"mcp__{SERVER_NAME}__read_spreadsheet",
        f"mcp__{SERVER_NAME}__read_document",
        f"mcp__{SERVER_NAME}__calculate",
        f"mcp__{SERVER_NAME}__describe_image",
    ]
    if config.firecrawl_api_key:
        names.append(f"mcp__{SERVER_NAME}__firecrawl_fetch")
    return names
