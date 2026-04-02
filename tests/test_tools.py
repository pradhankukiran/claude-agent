"""Tests for Exa tool wrappers."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from claude_agent.tools.exa_search import exa_search as _exa_search_tool, _format_results
from claude_agent.tools.exa_fetch import exa_fetch as _exa_fetch_tool, _format_contents
from claude_agent.tools.exa_answer import exa_answer as _exa_answer_tool, _format_answer

# The @tool decorator wraps handlers in SdkMcpTool; extract the raw handler
exa_search = _exa_search_tool.handler
exa_fetch = _exa_fetch_tool.handler
exa_answer = _exa_answer_tool.handler


def _make_result(**kwargs):
    defaults = {
        "title": "Test Page",
        "url": "https://example.com",
        "published_date": "2025-01-01",
        "text": "Some content here.",
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def _make_search_response(results):
    return SimpleNamespace(results=results)


def _make_answer_response(answer, citations=None):
    return SimpleNamespace(answer=answer, citations=citations or [])


class TestFormatResults:
    def test_empty(self):
        resp = _make_search_response([])
        assert _format_results(resp) == "No results found."

    def test_single_result(self):
        resp = _make_search_response([_make_result()])
        text = _format_results(resp)
        assert "Test Page" in text
        assert "https://example.com" in text
        assert "Some content here." in text

    def test_multiple_results(self):
        resp = _make_search_response([_make_result(), _make_result(title="Page 2")])
        text = _format_results(resp)
        assert "1. Test Page" in text
        assert "2. Page 2" in text


class TestFormatContents:
    def test_empty(self):
        resp = _make_search_response([])
        assert _format_contents(resp) == "No content extracted."

    def test_with_content(self):
        resp = _make_search_response([_make_result()])
        text = _format_contents(resp)
        assert "Test Page" in text
        assert "Some content here." in text


class TestFormatAnswer:
    def test_basic(self):
        resp = _make_answer_response("42 is the answer.")
        assert "42 is the answer." in _format_answer(resp)

    def test_with_citations(self):
        citation = SimpleNamespace(title="Source", url="https://src.com")
        resp = _make_answer_response("The answer.", [citation])
        text = _format_answer(resp)
        assert "Sources" in text
        assert "[Source](https://src.com)" in text


@pytest.mark.asyncio
class TestExaSearchTool:
    @patch("claude_agent.tools.exa_search.get_exa")
    async def test_success(self, mock_get):
        mock_exa = MagicMock()
        mock_exa.search.return_value = _make_search_response([_make_result()])
        mock_get.return_value = mock_exa

        result = await exa_search({"query": "test"})
        assert "isError" not in result
        assert "Test Page" in result["content"][0]["text"]

    @patch("claude_agent.tools.exa_search.get_exa")
    async def test_error(self, mock_get):
        mock_exa = MagicMock()
        mock_exa.search.side_effect = RuntimeError("API down")
        mock_get.return_value = mock_exa

        result = await exa_search({"query": "test"})
        assert result["isError"] is True
        assert "API down" in result["content"][0]["text"]


@pytest.mark.asyncio
class TestExaFetchTool:
    @patch("claude_agent.tools.exa_fetch.get_exa")
    async def test_success(self, mock_get):
        mock_exa = MagicMock()
        mock_exa.get_contents.return_value = _make_search_response([_make_result()])
        mock_get.return_value = mock_exa

        result = await exa_fetch({"urls": ["https://example.com"]})
        assert "isError" not in result
        assert "Test Page" in result["content"][0]["text"]


@pytest.mark.asyncio
class TestExaAnswerTool:
    @patch("claude_agent.tools.exa_answer.get_exa")
    async def test_success(self, mock_get):
        mock_exa = MagicMock()
        mock_exa.answer.return_value = _make_answer_response("42")
        mock_get.return_value = mock_exa

        result = await exa_answer({"query": "what is 6*7?"})
        assert "isError" not in result
        assert "42" in result["content"][0]["text"]
