from __future__ import annotations
import asyncio
from .config import Config
from .cache import JsonCache, infer_ttl_seconds
from .health import HealthStore
from .models import SearchResponse, FetchResponse
from .providers import searxng, ddgs_provider, scrapling_provider, crawl4ai_provider

QUALITY_MIN_RESULTS = 5

class WebRouter:
    def __init__(self, config: Config | None = None):
        self.config = config or Config()
        self.cache = JsonCache(self.config.cache_dir)
        self.health = HealthStore(self.config.cache_dir / "provider-health.json")

    async def search(self, query: str, limit: int = 10, quality: str = "auto", allow_stale: bool = False, force: bool = False, ttl_seconds: int | None = None, use_proxy: bool = False) -> SearchResponse:
        key = self.cache.key("search", {"q": query.lower().strip(), "limit": limit, "quality": quality, "proxy": use_proxy})
        if not force:
            cached, state = self.cache.get(key, allow_stale=allow_stale)
            if cached:
                payload = cached["payload"]
                resp = SearchResponse.model_validate(payload)
                resp.cache = state
                resp.stale = state == "stale-hit"
                resp.meta.update({"cached_at": cached["created_at"], "expires_at": cached["expires_at"]})
                return resp

        chain=[]
        meta={}
        # 1. Broad cheap search unless caller explicitly wants google.
        if quality in ("auto", "broad"):
            try:
                chain.append("searxng")
                sx, sx_meta = await searxng.search(query, self.config.searxng_url, self.config.searxng_engines, limit=limit)
                meta["searxng"] = sx_meta
                self.health.record("searxng", ok=bool(sx), result_count=len(sx))
                if len(sx) >= QUALITY_MIN_RESULTS and quality == "broad":
                    return self._store_response(key, SearchResponse(query=query, results=sx, provider_chain=chain, meta=meta), query, ttl_seconds)
                if len(sx) >= QUALITY_MIN_RESULTS and quality == "auto" and not self._needs_google(query):
                    return self._store_response(key, SearchResponse(query=query, results=sx, provider_chain=chain, meta=meta), query, ttl_seconds)
            except Exception as e:
                meta["searxng_error"] = str(e)[:500]
                self.health.record("searxng", ok=False, error=str(e)[:500])

            try:
                chain.append("ddgs")
                ddg, ddg_meta = await asyncio.to_thread(ddgs_provider.search, query, limit)
                meta["ddgs"] = ddg_meta
                self.health.record("ddgs", ok=bool(ddg), result_count=len(ddg), error=ddg_meta.get("error"))
                if len(ddg) >= QUALITY_MIN_RESULTS and quality == "broad":
                    return self._store_response(key, SearchResponse(query=query, results=ddg, provider_chain=chain, meta=meta), query, ttl_seconds)
                if len(ddg) >= QUALITY_MIN_RESULTS and quality == "auto" and not self._needs_google(query):
                    return self._store_response(key, SearchResponse(query=query, results=ddg, provider_chain=chain, meta=meta), query, ttl_seconds)
            except Exception as e:
                meta["ddgs_error"] = str(e)[:500]
                self.health.record("ddgs", ok=False, error=str(e)[:500])

        direct = []
        direct_meta = {}
        # 2. Scrapling direct Google-style search. Skip when caller explicitly requests proxy-only.
        if not use_proxy:
            chain.append("scrapling_direct")
            direct, direct_meta = await asyncio.to_thread(scrapling_provider.google_search, query, limit, None, self.config.default_region, self.config.default_lang)
            meta["scrapling_direct"] = direct_meta
            self.health.record("scrapling_direct", ok=bool(direct) and not direct_meta.get("blocked"), blocked=bool(direct_meta.get("blocked")), result_count=len(direct), seconds=direct_meta.get("seconds"), error=direct_meta.get("error"))
            if len(direct) >= QUALITY_MIN_RESULTS and not direct_meta.get("blocked"):
                return self._store_response(key, SearchResponse(query=query, results=direct, provider_chain=chain, meta=meta), query, ttl_seconds)

        # 3. Retry/use proxy when direct fails/weak or caller explicitly asks proxy.
        proxy = self.config.proxy_url()
        if proxy:
            chain.append("scrapling_proxy")
            proxied, proxy_meta = await asyncio.to_thread(scrapling_provider.google_search, query, limit, proxy, self.config.default_region, self.config.default_lang)
            meta["scrapling_proxy"] = {k:v for k,v in proxy_meta.items() if k != "proxy_url"}
            self.health.record("scrapling_proxy", ok=bool(proxied) and not proxy_meta.get("blocked"), blocked=bool(proxy_meta.get("blocked")), result_count=len(proxied), seconds=proxy_meta.get("seconds"), error=proxy_meta.get("error"))
            if proxied and not proxy_meta.get("blocked"):
                return self._store_response(key, SearchResponse(query=query, results=proxied, provider_chain=chain, meta=meta), query, ttl_seconds)

        blocked = bool(direct_meta.get("blocked"))
        status = "blocked" if blocked else "empty"
        resp = SearchResponse(query=query, results=direct, provider_chain=chain, blocked=blocked, meta=meta)
        return self._store_response(key, resp, query, ttl_seconds, status=status)

    def fetch(self, url: str, js: bool = False, use_proxy: bool = False, provider: str = "scrapling") -> FetchResponse:
        if provider == "crawl4ai":
            resp = crawl4ai_provider.extract(url)
            self.health.record("crawl4ai", ok=bool(resp.markdown) and not resp.meta.get("error"), result_count=1 if resp.markdown else 0, error=resp.meta.get("error"))
            return resp
        proxy = self.config.proxy_url() if use_proxy else None
        resp = scrapling_provider.fetch(url, proxy=proxy, js=js)
        self.health.record(resp.provider, ok=bool(resp.text), result_count=1 if resp.text else 0)
        return resp

    def _needs_google(self, query: str) -> bool:
        q=query.lower()
        return any(x in q for x in ("site:", "github", "rank", "ranking", "serp", "seo", "latest", "best", "top"))

    def _store_response(self, key: str, resp: SearchResponse, query: str, ttl_seconds: int | None = None, status: str | None = None) -> SearchResponse:
        status = status or ("blocked" if resp.blocked else ("success" if resp.results else "empty"))
        ttl = infer_ttl_seconds(query, status=status, override=ttl_seconds)
        resp.cache = "miss"
        resp.meta.update({"cache_status": status, "ttl_seconds": ttl})
        self.cache.set(key, resp.model_dump(), ttl, status=status)
        return resp
