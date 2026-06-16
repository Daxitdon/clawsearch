from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
import urllib.request

from ..models import SearchResult
from ..quality import enrich_result

REDDIT_SEARCH_URL = "https://www.reddit.com/search.json"
FRESHNESS_TO_REDDIT_T = {
    "1h": "hour",
    "24h": "day",
    "7d": "week",
    "30d": "month",
}


def reddit_search_url(query: str, limit: int = 10, freshness: str | None = None) -> str:
    params: dict[str, str | int] = {
        "q": query,
        "sort": "new",
        "restrict_sr": "false",
        "limit": limit,
    }
    if freshness in FRESHNESS_TO_REDDIT_T:
        params["t"] = FRESHNESS_TO_REDDIT_T[freshness]
    return f"{REDDIT_SEARCH_URL}?{urlencode(params)}"


def _reddit_url(permalink: str) -> str:
    permalink = permalink or ""
    if permalink.startswith("http://") or permalink.startswith("https://"):
        url = permalink
    else:
        url = f"https://www.reddit.com{permalink}"
    return url.rstrip("/")


def _post_to_result(data: dict, rank: int) -> SearchResult:
    title = data.get("title") or "Reddit post"
    subreddit = data.get("subreddit") or "reddit"
    author = data.get("author") or "unknown"
    score = data.get("score") or 0
    comments = data.get("num_comments") or 0
    created = data.get("created_utc") or ""
    text = (data.get("selftext") or data.get("url") or "").strip().replace("\n", " ")
    if len(text) > 180:
        text = text[:177].rstrip() + "..."
    snippet = f"u/{author}; {score} points, {comments} comments"
    if created:
        snippet += f", created_utc {created}"
    if text:
        snippet += f" — {text}"
    result = SearchResult(
        title=f"r/{subreddit} — {title}",
        url=_reddit_url(data.get("permalink", "")),
        snippet=snippet,
        rank=rank,
        source="reddit",
    )
    return enrich_result(result)


def parse_reddit_posts(payload: dict) -> list[SearchResult]:
    results: list[SearchResult] = []
    children = payload.get("data", {}).get("children", [])
    for idx, child in enumerate(children, start=1):
        results.append(_post_to_result(child.get("data", {}), idx))
    return results


def parse_pullpush_posts(payload: dict) -> list[SearchResult]:
    results: list[SearchResult] = []
    for idx, data in enumerate(payload.get("data", []), start=1):
        results.append(_post_to_result(data, idx))
    return results


def pullpush_search_url(query: str, limit: int = 10, freshness: str | None = None) -> str:
    params: dict[str, str | int] = {
        "title": query,
        "size": limit,
        "sort": "desc",
        "sort_type": "created_utc",
    }
    windows = {"1h": timedelta(hours=1), "24h": timedelta(days=1), "7d": timedelta(days=7), "30d": timedelta(days=30)}
    if freshness in windows:
        params["after"] = int((datetime.now(timezone.utc) - windows[freshness]).timestamp())
    return f"https://api.pullpush.io/reddit/search/submission/?{urlencode(params)}"


def _load_json_url(url: str, timeout: float) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "clawsearch/0.1 public search adapter"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search(query: str, limit: int = 10, freshness: str | None = None, timeout: float = 15.0) -> tuple[list[SearchResult], dict]:
    url = reddit_search_url(query, limit=limit, freshness=freshness)
    meta = {"url": url}
    try:
        payload = _load_json_url(url, timeout)
        results = parse_reddit_posts(payload)
        meta.update({"count": len(results), "provider": "reddit_json"})
        if results:
            return results[:limit], meta
    except Exception as e:
        meta["reddit_json_error"] = str(e)[:300]

    fallback_url = pullpush_search_url(query, limit=limit, freshness=freshness)
    payload = _load_json_url(fallback_url, max(timeout, 30.0))
    results = parse_pullpush_posts(payload)
    meta.update({"fallback_url": fallback_url, "count": len(results), "provider": "pullpush"})
    return results[:limit], meta
