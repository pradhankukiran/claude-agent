"""Tests for URL cache in _clients.py."""

from claude_agent.tools._clients import _url_cache, get_cached, set_cached


def setup_function():
    """Clear cache before each test."""
    _url_cache.clear()


def test_miss():
    assert get_cached("https://example.com") is None


def test_hit():
    set_cached("https://example.com", "content")
    assert get_cached("https://example.com") == "content"


def test_lru_eviction():
    for i in range(60):
        set_cached(f"https://example.com/{i}", f"content-{i}")

    # First 10 should be evicted (cache max is 50)
    assert get_cached("https://example.com/0") is None
    assert get_cached("https://example.com/9") is None

    # Recent entries should remain
    assert get_cached("https://example.com/59") == "content-59"
    assert get_cached("https://example.com/50") == "content-50"


def test_access_refreshes():
    set_cached("https://a.com", "a")
    set_cached("https://b.com", "b")

    # Access 'a' to refresh it
    get_cached("https://a.com")

    # Fill cache to evict old entries — need 49 to push 'b' out but keep 'a'
    # Cache has: a (refreshed), b, then we add 49 more = 51 total, evicts 'b' first
    for i in range(49):
        set_cached(f"https://c.com/{i}", f"c-{i}")

    # 'a' was refreshed so it's near the end; 'b' was oldest, should be evicted
    assert get_cached("https://a.com") == "a"
    assert get_cached("https://b.com") is None
