from __future__ import annotations
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import time, orjson

CURRENT_WORDS = ("latest", "today", "breaking", "current", "now", "this week", "news", "recent", "2026", "2025")
SEO_WORDS = ("rank", "ranking", "serp", "seo", "position", "competitor", "best", "top")
DOC_WORDS = ("site:", "github", "docs", "documentation", "api reference", "changelog", "npm", "pypi", "repo", "repository")

def infer_ttl_seconds(query: str, status: str = "success", override: int | None = None) -> int:
    if override:
        return max(60, override)
    q = query.lower()
    if status == "blocked": return 10 * 60
    if status == "empty": return 5 * 60
    if any(w in q for w in CURRENT_WORDS): return 60 * 60
    if any(w in q for w in SEO_WORDS): return 4 * 3600
    if any(w in q for w in DOC_WORDS): return 3 * 24 * 3600
    return 24 * 3600

def now_ms() -> int:
    return int(time.time() * 1000)

class JsonCache:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def key(self, namespace: str, payload: dict) -> str:
        raw = orjson.dumps({"namespace": namespace, **payload}, option=orjson.OPT_SORT_KEYS)
        return sha256(raw).hexdigest()

    def path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def get(self, key: str, allow_stale: bool = False) -> tuple[dict | None, str]:
        p = self.path(key)
        if not p.exists(): return None, "miss"
        data = orjson.loads(p.read_bytes())
        if now_ms() < data.get("expires_at", 0): return data, "hit"
        if allow_stale and data.get("payload", {}).get("results"):
            return data, "stale-hit"
        return None, "miss"

    def set(self, key: str, payload: dict, ttl_seconds: int, status: str = "success") -> dict:
        created = now_ms()
        data = {
            "created_at": created,
            "expires_at": created + ttl_seconds * 1000,
            "ttl_seconds": ttl_seconds,
            "status": status,
            "payload": payload,
        }
        self.path(key).write_bytes(orjson.dumps(data, option=orjson.OPT_INDENT_2))
        return data
