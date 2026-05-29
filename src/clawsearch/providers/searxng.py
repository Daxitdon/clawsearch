from __future__ import annotations
import httpx
from ..models import SearchResult

async def search(query: str, base_url: str, engines: str, limit: int = 10, timeout: float = 12.0) -> tuple[list[SearchResult], dict]:
    params = {"q": query, "format": "json", "engines": engines}
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.get(f"{base_url.rstrip('/')}/search", params=params)
        r.raise_for_status()
        data = r.json()
    results=[]
    seen=set()
    for item in data.get("results", [])[:limit*2]:
        url=item.get("url")
        title=item.get("title") or url
        if not url or url in seen: continue
        seen.add(url)
        results.append(SearchResult(title=title, url=url, snippet=item.get("content"), rank=len(results)+1, source="searxng"))
        if len(results) >= limit: break
    meta={"unresponsive_engines": data.get("unresponsive_engines", []), "answers": data.get("answers", [])}
    return results, meta
