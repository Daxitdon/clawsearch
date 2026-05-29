from __future__ import annotations
from pathlib import Path
import time, orjson

class HealthStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            return orjson.loads(self.path.read_bytes())
        except Exception:
            return {}

    def _save(self, data: dict) -> None:
        self.path.write_bytes(orjson.dumps(data, option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS))

    def record(self, provider: str, ok: bool, blocked: bool = False, error: str | None = None, result_count: int | None = None, seconds: float | None = None) -> None:
        data = self._load()
        rec = data.get(provider, {"successes": 0, "failures": 0, "blocked": 0, "events": []})
        if ok:
            rec["successes"] = rec.get("successes", 0) + 1
        else:
            rec["failures"] = rec.get("failures", 0) + 1
        if blocked:
            rec["blocked"] = rec.get("blocked", 0) + 1
        rec["last_ok"] = bool(ok)
        rec["last_error"] = error
        rec["last_result_count"] = result_count
        rec["last_seconds"] = seconds
        rec["last_ts"] = int(time.time() * 1000)
        events = rec.get("events", [])[-19:]
        events.append({"ts": rec["last_ts"], "ok": ok, "blocked": blocked, "error": error, "result_count": result_count, "seconds": seconds})
        rec["events"] = events
        data[provider] = rec
        self._save(data)

    def summary(self) -> dict:
        return self._load()
