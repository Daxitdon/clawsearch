from __future__ import annotations
from typing import Literal
from fastapi import FastAPI
from pydantic import BaseModel, Field
from .router import WebRouter

app = FastAPI(
    title="ClawSearch",
    version="0.1.0",
    description="Agent-ready metasearch, Google-style fallback, and page extraction — self-hosted.",
)

class SearchRequest(BaseModel):
    q: str = Field(..., description="Search query")
    limit: int = Field(10, ge=1, le=50)
    quality: Literal["auto", "broad", "google"] = "auto"
    source: Literal["web", "hn", "github", "reddit", "producthunt", "youtube"] | None = None
    freshness: Literal["1h", "24h", "7d", "30d"] | None = None
    proxy: bool = False
    force: bool = False
    allow_stale: bool = False
    ttl_seconds: int | None = None

class FetchRequest(BaseModel):
    url: str
    js: bool = False
    proxy: bool = False
    provider: Literal["scrapling", "crawl4ai"] = "scrapling"

@app.get("/")
def root():
    return {"name": "ClawSearch", "version": "0.1.0", "docs": "/docs"}

@app.get("/health")
def health():
    router = WebRouter()
    return {"ok": True, "providers": router.health.summary()}

@app.post("/search")
async def search(req: SearchRequest):
    router = WebRouter()
    resp = await router.search(
        req.q,
        limit=req.limit,
        quality=req.quality,
        use_proxy=req.proxy,
        force=req.force,
        allow_stale=req.allow_stale,
        ttl_seconds=req.ttl_seconds,
        source=None if req.source == "web" else req.source,
        freshness=req.freshness,
    )
    return resp.model_dump()

@app.post("/fetch")
def fetch(req: FetchRequest):
    router = WebRouter()
    resp = router.fetch(req.url, js=req.js, use_proxy=req.proxy, provider=req.provider)
    return resp.model_dump()

@app.post("/extract")
def extract(req: FetchRequest):
    # Alias for fetch(provider=crawl4ai) unless caller chooses otherwise.
    provider = req.provider if req.provider != "scrapling" else "crawl4ai"
    router = WebRouter()
    resp = router.fetch(req.url, js=req.js, use_proxy=req.proxy, provider=provider)
    return resp.model_dump()
