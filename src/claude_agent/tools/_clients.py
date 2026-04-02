"""Lazy singleton clients and shared caches."""

from __future__ import annotations

from collections import OrderedDict
from os import environ

_exa_client = None
_firecrawl_client = None
_httpx_client = None

# Simple LRU cache for URL fetch results
_url_cache: OrderedDict[str, str] = OrderedDict()
_URL_CACHE_MAX = 50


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


def get_httpx():
    """Return a cached httpx client instance."""
    global _httpx_client
    if _httpx_client is None:
        import httpx

        _httpx_client = httpx.Client(follow_redirects=True, timeout=60)
    return _httpx_client


def get_cached(url: str) -> str | None:
    """Get a cached URL fetch result."""
    if url in _url_cache:
        _url_cache.move_to_end(url)
        return _url_cache[url]
    return None


def set_cached(url: str, content: str) -> None:
    """Cache a URL fetch result with LRU eviction."""
    _url_cache[url] = content
    _url_cache.move_to_end(url)
    while len(_url_cache) > _URL_CACHE_MAX:
        _url_cache.popitem(last=False)
