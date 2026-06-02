import asyncio

from clawsearch.models import SearchResult
from clawsearch.router import SOURCE_ADAPTERS, WebRouter


def test_router_uses_hn_adapter_when_source_is_hn(monkeypatch, tmp_path):
    called = {}

    def fake_search(query, limit=10, freshness=None):
        called.update({"query": query, "limit": limit, "freshness": freshness})
        return [SearchResult(title="HN result", url="https://news.ycombinator.com/item?id=1", rank=1, source="hn")], {"count": 1}

    monkeypatch.setattr("clawsearch.router.hn_provider.search", fake_search)
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path

    resp = asyncio.run(router.search("agent search", source="hn", limit=3, freshness="24h"))

    assert called == {"query": "agent search", "limit": 3, "freshness": "24h"}
    assert resp.provider_chain == ["hn"]
    assert resp.results[0].source == "hn"


def test_router_uses_github_adapter_when_source_is_github(monkeypatch, tmp_path):
    called = {}

    def fake_search(query, limit=10, freshness=None):
        called.update({"query": query, "limit": limit, "freshness": freshness})
        return [SearchResult(title="owner/repo", url="https://github.com/owner/repo", rank=1, source="github")], {"count": 1}

    monkeypatch.setattr("clawsearch.router.github_provider.search", fake_search)
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path

    resp = asyncio.run(router.search("agent sdk", source="github", limit=4, freshness="7d"))

    assert called == {"query": "agent sdk", "limit": 4, "freshness": "7d"}
    assert resp.provider_chain == ["github"]
    assert resp.results[0].source == "github"


def test_router_uses_reddit_adapter_when_source_is_reddit(monkeypatch, tmp_path):
    called = {}

    def fake_search(query, limit=10, freshness=None):
        called.update({"query": query, "limit": limit, "freshness": freshness})
        return [SearchResult(title="r/programming — Post", url="https://reddit.com/r/programming/comments/1/post", rank=1, source="reddit")], {"count": 1}

    monkeypatch.setattr("clawsearch.router.reddit_provider.search", fake_search)
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path

    resp = asyncio.run(router.search("agent search", source="reddit", limit=2, freshness="24h"))

    assert called == {"query": "agent search", "limit": 2, "freshness": "24h"}
    assert resp.provider_chain == ["reddit"]
    assert resp.results[0].source == "reddit"


def test_router_uses_producthunt_adapter_when_source_is_producthunt(monkeypatch, tmp_path):
    called = {}

    def fake_search(query, limit=10, freshness=None):
        called.update({"query": query, "limit": limit, "freshness": freshness})
        return [SearchResult(title="Launch", url="https://producthunt.com/posts/launch", rank=1, source="producthunt")], {"count": 1}

    monkeypatch.setattr("clawsearch.router.producthunt_provider.search", fake_search)
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path

    resp = asyncio.run(router.search("agent", source="producthunt", limit=2, freshness="7d"))

    assert called == {"query": "agent", "limit": 2, "freshness": "7d"}
    assert resp.provider_chain == ["producthunt"]
    assert resp.results[0].source == "producthunt"


def test_router_uses_youtube_adapter_when_source_is_youtube(monkeypatch, tmp_path):
    called = {}

    def fake_search(query, limit=10, freshness=None):
        called.update({"query": query, "limit": limit, "freshness": freshness})
        return [SearchResult(title="Video", url="https://www.youtube.com/watch?v=abc", rank=1, source="youtube")], {"count": 1}

    monkeypatch.setattr("clawsearch.router.youtube_provider.search", fake_search)
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path

    resp = asyncio.run(router.search("agent", source="youtube", limit=2, freshness="7d"))

    assert called == {"query": "agent", "limit": 2, "freshness": "7d"}
    assert resp.provider_chain == ["youtube"]
    assert resp.results[0].source == "youtube"


def test_router_rejects_unknown_direct_source(tmp_path):
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path

    resp = asyncio.run(router.search("agent", source="not-a-source", limit=2))

    assert resp.provider_chain == []
    assert resp.results == []
    assert resp.meta["unsupported_source"] == "not-a-source"
    assert resp.meta["supported_sources"] == sorted(SOURCE_ADAPTERS)
