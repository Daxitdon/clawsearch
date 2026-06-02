from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Any, Literal

class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str | None = None
    rank: int
    source: str
    score: float | None = None
    source_type: str | None = None
    reject_reason: str | None = None

class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    provider_chain: list[str] = Field(default_factory=list)
    cache: Literal["hit", "miss", "stale-hit"] = "miss"
    stale: bool = False
    blocked: bool = False
    meta: dict[str, Any] = Field(default_factory=dict)

class FetchResponse(BaseModel):
    url: str
    status: int | None = None
    text: str | None = None
    markdown: str | None = None
    provider: str
    meta: dict[str, Any] = Field(default_factory=dict)
