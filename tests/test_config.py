"""Tests for config loading."""

import pytest

from claude_agent.config import load_config


def test_load_config_from_env(monkeypatch):
    monkeypatch.setattr("claude_agent.config.load_dotenv", lambda: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("EXA_API_KEY", "exa-test")
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_AGENT_MODEL", raising=False)
    monkeypatch.delenv("CLAUDE_AGENT_MAX_TURNS", raising=False)
    monkeypatch.delenv("CLAUDE_AGENT_MAX_BUDGET", raising=False)

    config = load_config()
    assert config.anthropic_api_key == "sk-test"
    assert config.exa_api_key == "exa-test"
    assert config.firecrawl_api_key is None
    assert config.model is None
    assert config.max_turns == 50  # default when env var not set
    assert config.max_budget == 5.0  # default when env var not set


def test_load_config_with_overrides(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("EXA_API_KEY", "exa-test")

    config = load_config(model="opus", max_turns=10, max_budget=1.0)
    assert config.model == "opus"
    assert config.max_turns == 10
    assert config.max_budget == 1.0


def test_missing_required_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    # Prevent dotenv from loading .env file which may contain the key
    monkeypatch.setattr("claude_agent.config.load_dotenv", lambda: None)

    with pytest.raises(KeyError, match="ANTHROPIC_API_KEY"):
        load_config()


def test_firecrawl_key_present(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("EXA_API_KEY", "exa-test")
    monkeypatch.setenv("FIRECRAWL_API_KEY", "fc-test")

    config = load_config()
    assert config.firecrawl_api_key == "fc-test"


def test_firecrawl_empty_string_is_none(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("EXA_API_KEY", "exa-test")
    monkeypatch.setenv("FIRECRAWL_API_KEY", "")

    config = load_config()
    assert config.firecrawl_api_key is None
