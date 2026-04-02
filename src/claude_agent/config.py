"""Environment-based configuration."""

from __future__ import annotations

from dataclasses import dataclass
from os import environ

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    anthropic_api_key: str
    exa_api_key: str
    firecrawl_api_key: str | None = None
    model: str | None = None
    max_turns: int | None = 50  # None = no limit
    max_budget: float | None = 5.0  # None = no limit


def load_config(**overrides: object) -> Config:
    """Load config from .env + environment, with CLI overrides on top.

    Override keys use the Config field names (e.g. model, max_turns).
    """
    load_dotenv()

    # Map Config field names → env var names for optional fields
    _OPT_MAP = {
        "firecrawl_api_key": "FIRECRAWL_API_KEY",
        "model": "CLAUDE_AGENT_MODEL",
        "max_turns": "CLAUDE_AGENT_MAX_TURNS",
        "max_budget": "CLAUDE_AGENT_MAX_BUDGET",
    }

    def _get(env_key: str) -> str:
        val = environ.get(env_key)
        if val is None:
            raise KeyError(f"Missing required environment variable: {env_key}")
        return val

    def _opt(field: str, default: str | None = None) -> str | None:
        if field in overrides and overrides[field] is not None:
            return str(overrides[field])
        return environ.get(_OPT_MAP[field], default)

    return Config(
        anthropic_api_key=_get("ANTHROPIC_API_KEY"),
        exa_api_key=_get("EXA_API_KEY"),
        firecrawl_api_key=_opt("firecrawl_api_key") or None,
        model=_opt("model") or None,
        max_turns=int(v) if (v := _opt("max_turns", "50")) and v != "0" else None,
        max_budget=float(v) if (v := _opt("max_budget", "5.0")) and v != "0" else None,
    )
