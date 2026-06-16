from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
import urllib.request
import orjson

from ..models import SearchResult
from ..quality import enrich_result

GITHUB_REPO_SEARCH_URL = "https://api.github.com/search/repositories"
FRESHNESS_WINDOWS = {
    "1h": timedelta(hours=1),
    "24h": timedelta(days=1),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}
FRESHNESS_DAYS = {key: max(1, window.days or 1) for key, window in FRESHNESS_WINDOWS.items()}


def github_search_url(query: str, limit: int = 10, freshness: str | None = None) -> str:
    q = query
    if freshness in FRESHNESS_DAYS:
        since = (datetime.now(timezone.utc) - timedelta(days=FRESHNESS_DAYS[freshness])).date().isoformat()
        q = f"{query} pushed:>{since}"
    params = {
        "q": q,
        "sort": "updated",
        "order": "desc",
        "per_page": limit,
    }
    return f"{GITHUB_REPO_SEARCH_URL}?{urlencode(params)}"


def _parse_github_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def filter_items_by_freshness(items: list[dict], freshness: str | None) -> list[dict]:
    window = FRESHNESS_WINDOWS.get(freshness or "")
    if window is None:
        return items
    cutoff = datetime.now(timezone.utc) - window
    filtered: list[dict] = []
    for item in items:
        dt = _parse_github_timestamp(item.get("pushed_at") or item.get("updated_at"))
        if dt is None:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if dt >= cutoff:
            filtered.append(item)
    return filtered


def parse_repo_items(payload: dict) -> list[SearchResult]:
    results: list[SearchResult] = []
    for idx, item in enumerate(payload.get("items", []), start=1):
        full_name = item.get("full_name") or item.get("name") or "unknown/repo"
        url = item.get("html_url") or f"https://github.com/{full_name}"
        description = item.get("description") or ""
        stars = item.get("stargazers_count") or 0
        forks = item.get("forks_count") or 0
        language = item.get("language") or "unknown"
        updated = item.get("updated_at") or ""
        snippet = f"{description} — {stars} stars, {forks} forks, {language}"
        if updated:
            snippet += f", updated {updated}"
        result = SearchResult(title=full_name, url=url, snippet=snippet, rank=idx, source="github")
        results.append(enrich_result(result))
    return results


def search(query: str, limit: int = 10, freshness: str | None = None, timeout: float = 15.0) -> tuple[list[SearchResult], dict]:
    url = github_search_url(query, limit=limit, freshness=freshness)
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "clawsearch"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = orjson.loads(resp.read())
    items = filter_items_by_freshness(payload.get("items", []), freshness)
    results = parse_repo_items({**payload, "items": items})
    return results[:limit], {"url": url, "count": len(results), "total_count": payload.get("total_count")}
