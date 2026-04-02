"""Lazy singleton clients for Exa and Firecrawl."""

from __future__ import annotations

from os import environ

_exa_client = None
_firecrawl_client = None


def get_exa():
    """Return a cached Exa client instance."""
    global _exa_client
    if _exa_client is None:
        from exa_py import Exa

        _exa_client = Exa(api_key=environ["EXA_API_KEY"])
    return _exa_client


def get_firecrawl():
    """Return a cached Firecrawl client instance."""
    global _firecrawl_client
    if _firecrawl_client is None:
        from firecrawl import FirecrawlApp

        _firecrawl_client = FirecrawlApp(api_key=environ["FIRECRAWL_API_KEY"])
    return _firecrawl_client
