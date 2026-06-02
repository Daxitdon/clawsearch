from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
import urllib.request
import orjson

from ..models import SearchResult
from ..quality import enrich_result

ALGOLIA_URL = "https://hn.algolia.com/api/v1/search_by_date"
FRESHNESS_SECONDS = {
    "1h": 3600,
    "24h": 86400,
    "7d": 7 * 86400,
    "30d": 30 * 86400,
}


def hn_search_url(query: str, limit: int = 10, freshness: str | None = None) -> str:
    params: dict[str, str | int] = {
        "query": query,
        "tags": "story",
        "hitsPerPage": limit,
    }
    if freshness in FRESHNESS_SECONDS:
        since = int((datetime.now(timezone.utc) - timedelta(seconds=FRESHNESS_SECONDS[freshness])).timestamp())
        params["numericFilters"] = f"created_at_i>{since}"
    return f"{ALGOLIA_URL}?{urlencode(params)}"


def parse_hn_hits(payload: dict) -> list[SearchResult]:
    results: list[SearchResult] = []
    for idx, hit in enumerate(payload.get("hits", []), start=1):
        object_id = str(hit.get("objectID") or "")
        title = hit.get("title") or hit.get("story_title") or hit.get("comment_text") or f"HN item {object_id}"
        url = hit.get("url") or f"https://news.ycombinator.com/item?id={object_id}"
        points = hit.get("points") or 0
        comments = hit.get("num_comments") or 0
        created = hit.get("created_at") or ""
        snippet = f"{points} points, {comments} comments"
        if created:
            snippet += f", created {created}"
        result = SearchResult(title=title, url=url, snippet=snippet, rank=idx, source="hn")
        results.append(enrich_result(result))
    return results


def search(query: str, limit: int = 10, freshness: str | None = None, timeout: float = 15.0) -> tuple[list[SearchResult], dict]:
    url = hn_search_url(query, limit=limit, freshness=freshness)
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        payload = orjson.loads(resp.read())
    results = parse_hn_hits(payload)
    return results[:limit], {"url": url, "count": len(results)}
