from datetime import datetime, timedelta, timezone

from clawsearch.models import SearchResult, SearchResponse
from clawsearch.router import WebRouter
from clawsearch.quality import is_fresh_enough, make_x_snowflake_id


def test_x_snowflake_freshness_accepts_recent_and_rejects_old_statuses():
    recent_id = make_x_snowflake_id(datetime.now(timezone.utc) - timedelta(hours=2))
    old_id = make_x_snowflake_id(datetime.now(timezone.utc) - timedelta(days=20))

    assert is_fresh_enough(f"https://x.com/OpenAI/status/{recent_id}", "24h") is True
    assert is_fresh_enough(f"https://x.com/OpenAI/status/{old_id}", "7d") is False


def test_router_store_response_filters_stale_x_statuses(tmp_path):
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path
    recent_id = make_x_snowflake_id(datetime.now(timezone.utc) - timedelta(hours=3))
    old_id = make_x_snowflake_id(datetime.now(timezone.utc) - timedelta(days=10))
    response = SearchResponse(
        query="site:x.com agent launch",
        results=[
            SearchResult(title="old", url=f"https://x.com/a/status/{old_id}", rank=1, source="test"),
            SearchResult(title="recent", url=f"https://x.com/a/status/{recent_id}", rank=2, source="test"),
        ],
    )

    stored = router._store_response("freshness-test", response, response.query, freshness="7d")

    assert [r.title for r in stored.results] == ["recent"]
    assert stored.meta["freshness_rejected"] == 1


def test_router_store_response_marks_empty_after_all_results_filtered(tmp_path):
    router = WebRouter()
    router.config.cache_dir = tmp_path
    router.cache.root = tmp_path
    old_id = make_x_snowflake_id(datetime.now(timezone.utc) - timedelta(days=10))
    response = SearchResponse(
        query="site:x.com old launch",
        results=[SearchResult(title="old", url=f"https://x.com/a/status/{old_id}", rank=1, source="test")],
    )

    stored = router._store_response("freshness-empty-test", response, response.query, freshness="7d")

    assert stored.results == []
    assert stored.meta["freshness_rejected"] == 1
    assert stored.meta["cache_status"] == "empty"
