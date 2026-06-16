from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .models import SearchResult

TRACKING_PREFIXES = ("utm_",)
TRACKING_PARAMS = {
    "ref",
    "ref_src",
    "s",
    "source",
    "fbclid",
    "gclid",
    "igshid",
    "mc_cid",
    "mc_eid",
}
SEO_LISTICLE_TERMS = (
    "top 100",
    "top 50",
    "top 25",
    "best ai tools",
    "best tools",
    "must try",
    "ultimate list",
    "affiliate",
)
HIGH_SIGNAL_TERMS = (
    "launch",
    "changelog",
    "github",
    "open source",
    "sdk",
    "api",
    "benchmark",
)

X_EPOCH_MS = 1288834974657
FRESHNESS_WINDOWS = {
    "1h": timedelta(hours=1),
    "24h": timedelta(days=1),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}


def make_x_snowflake_id(dt: datetime) -> int:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    ms = int(dt.timestamp() * 1000)
    return (ms - X_EPOCH_MS) << 22


def x_status_created_at(url: str) -> datetime | None:
    match = re.search(r"/status/(\d+)", url)
    if not match:
        return None
    try:
        tweet_id = int(match.group(1))
    except ValueError:
        return None
    ms = (tweet_id >> 22) + X_EPOCH_MS
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def is_fresh_enough(url: str, freshness: str | None, now: datetime | None = None) -> bool:
    if not freshness:
        return True
    window = FRESHNESS_WINDOWS.get(freshness)
    if window is None:
        return True
    source_type = classify_source_type(url)
    if source_type == "x_status":
        created_at = x_status_created_at(url)
        if created_at is None:
            return True
        now = now or datetime.now(timezone.utc)
        return created_at >= now - window
    return True


@dataclass(frozen=True)
class ResultQuality:
    canonical_url: str
    source_type: str
    score: float
    reject_reason: str | None = None


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    scheme = (parts.scheme or "https").lower()
    host = parts.netloc.lower()
    if host.startswith("www.") and host not in {"www.youtube.com"}:
        host = host[4:]

    query = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        low = key.lower()
        if low in TRACKING_PARAMS or any(low.startswith(prefix) for prefix in TRACKING_PREFIXES):
            continue
        query.append((key, value))

    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/")
    return urlunsplit((scheme, host, path, urlencode(query), ""))


def classify_source_type(url: str) -> str:
    parts = urlsplit(canonicalize_url(url))
    host = parts.netloc.lower()
    path = parts.path.lower()

    if host in {"x.com", "twitter.com"} and "/status/" in path:
        return "x_status"
    if host in {"reddit.com", "old.reddit.com", "www.reddit.com"} and "/comments/" in path:
        return "reddit_post"
    if host == "github.com":
        segments = [s for s in path.split("/") if s]
        if len(segments) == 2:
            return "github_repo"
        if len(segments) >= 4 and segments[2] in {"issues", "pull"}:
            return "github_issue" if segments[2] == "issues" else "github_pr"
        return "github"
    if host == "news.ycombinator.com" and path == "/item":
        return "hn_item"
    if host == "producthunt.com" and (path.startswith("/posts/") or path.startswith("/products/")):
        return "producthunt_post"
    if host in {"youtube.com", "www.youtube.com", "youtu.be"}:
        if host == "youtu.be" or path == "/watch" or path.startswith("/shorts/"):
            return "youtube_video"
    return "web"


def score_result_quality(result: SearchResult) -> ResultQuality:
    canonical = canonicalize_url(result.url)
    source_type = classify_source_type(canonical)
    text = f"{result.title} {result.snippet or ''} {canonical}".lower()

    score = max(0.0, 1.0 - (max(result.rank, 1) - 1) * 0.04)
    if source_type != "web":
        score += 0.25
    score += min(0.4, sum(0.08 for term in HIGH_SIGNAL_TERMS if term in text))

    reject_reason = None
    if any(term in text for term in SEO_LISTICLE_TERMS):
        score -= 0.65
        reject_reason = "seo_listicle_noise"
    if "directory" in text and "launch" not in text:
        score -= 0.25
        reject_reason = reject_reason or "directory_noise"

    return ResultQuality(
        canonical_url=canonical,
        source_type=source_type,
        score=round(max(0.0, min(score, 1.0)), 3),
        reject_reason=reject_reason,
    )


def enrich_result(result: SearchResult) -> SearchResult:
    quality = score_result_quality(result)
    result.url = quality.canonical_url
    result.score = quality.score
    result.source_type = quality.source_type
    result.reject_reason = quality.reject_reason
    return result
