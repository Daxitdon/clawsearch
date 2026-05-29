from __future__ import annotations
import time, urllib.parse
from ..models import SearchResult, FetchResponse

BLOCK_WORDS = ("sorry/index", "unusual traffic", "captcha", "are you a robot", "detected unusual")

def _blocked(url: str, text: str) -> bool:
    s=(url + "\n" + text).lower()
    return any(w in s for w in BLOCK_WORDS)

def google_search(query: str, limit: int = 10, proxy: str | None = None, region: str = "US", lang: str = "en", timeout: int = 70000) -> tuple[list[SearchResult], dict]:
    try:
        from scrapling.fetchers import StealthyFetcher
    except Exception as e:
        return [], {"error": f"scrapling unavailable: {e}", "blocked": False}
    q=urllib.parse.quote_plus(query)
    url=f"https://www.google.com/search?q={q}&hl={lang}&gl={region}&num={limit}"
    start=time.perf_counter()
    try:
        page=StealthyFetcher.fetch(url, headless=True, proxy=proxy, network_idle=True, timeout=timeout, block_webrtc=True, disable_resources=True)
        text=page.get_all_text(separator=" ")[:4000]
        blocked=_blocked(page.url, text)
        results=[]
        seen=set()
        if not blocked:
            for a in page.css("a"):
                href=a.attrib.get("href", "")
                title=a.get_all_text(separator=" ").strip().replace("\n", " ")
                if not href.startswith("http") or "google." in href or not title or href in seen:
                    continue
                seen.add(href)
                results.append(SearchResult(title=title[:180], url=href, snippet=None, rank=len(results)+1, source="scrapling_google_proxy" if proxy else "scrapling_google"))
                if len(results)>=limit: break
        meta={"blocked": blocked, "url": page.url, "seconds": round(time.perf_counter()-start,2), "status": getattr(page, "status", None), "proxy": bool(proxy)}
        return results, meta
    except Exception as e:
        return [], {"blocked": False, "error": f"{type(e).__name__}: {str(e)[:500]}", "seconds": round(time.perf_counter()-start,2), "proxy": bool(proxy), "url": url}

def fetch(url: str, proxy: str | None = None, js: bool = False, timeout: int = 45000) -> FetchResponse:
    try:
        if js:
            from scrapling.fetchers import DynamicFetcher
            page=DynamicFetcher.fetch(url, headless=True, network_idle=True, timeout=timeout, proxy=proxy)
        else:
            from scrapling.fetchers import Fetcher
            page=Fetcher.get(url, timeout=timeout/1000, proxy=proxy, stealthy_headers=True)
        body = page.body.decode("utf-8", "replace") if isinstance(page.body, (bytes, bytearray)) else (page.text or "")
        text = page.get_all_text(separator=" ") if hasattr(page, "get_all_text") else body
        return FetchResponse(url=page.url, status=page.status, text=text, provider="scrapling_dynamic" if js else "scrapling", meta={"proxy": bool(proxy), "body_chars": len(body)})
    except Exception as e:
        return FetchResponse(url=url, status=None, text=None, provider="scrapling_dynamic" if js else "scrapling", meta={"proxy": bool(proxy), "error": f"{type(e).__name__}: {str(e)[:500]}"})
