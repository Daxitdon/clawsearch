from __future__ import annotations
from ..models import SearchResult

def search(query: str, limit: int = 10) -> tuple[list[SearchResult], dict]:
    try:
        from ddgs import DDGS
    except Exception as e:
        return [], {"error": f"ddgs unavailable: {e}"}
    results=[]
    with DDGS() as ddgs:
        for item in ddgs.text(query, max_results=limit):
            url=item.get("href") or item.get("url")
            title=item.get("title") or url
            if not url: continue
            results.append(SearchResult(title=title, url=url, snippet=item.get("body"), rank=len(results)+1, source="ddgs"))
            if len(results)>=limit: break
    return results, {}
