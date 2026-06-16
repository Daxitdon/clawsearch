from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import re
import shutil
import subprocess
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from typing import Any
from defusedxml import ElementTree as ET

from ..models import SearchResult
from ..quality import enrich_result

YOUTUBE_RESULTS_URL = "https://www.youtube.com/results"
ATOM_NS = "{http://www.w3.org/2005/Atom}"
YT_NS = "{http://www.youtube.com/xml/schemas/2015}"
MEDIA_NS = "{http://search.yahoo.com/mrss/}"


def youtube_results_url(query: str) -> str:
    return f"{YOUTUBE_RESULTS_URL}?{urlencode({'search_query': query})}"


def _text(parent: Any, tag: str) -> str:
    child = parent.find(tag)
    return "" if child is None or child.text is None else child.text.strip()


def _fresh_enough(published: str, freshness: str | None) -> bool:
    if not freshness:
        return True
    windows = {"1h": timedelta(hours=1), "24h": timedelta(days=1), "7d": timedelta(days=7), "30d": timedelta(days=30)}
    if freshness not in windows:
        return True
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt >= datetime.now(timezone.utc) - windows[freshness]
    except Exception:
        return True


def parse_youtube_feed(xml_text: str, freshness: str | None = None, limit: int | None = None) -> list[SearchResult]:
    root = ET.fromstring(xml_text)
    results: list[SearchResult] = []
    for entry in root.findall(f".//{ATOM_NS}entry"):
        published = _text(entry, f"{ATOM_NS}published")
        if not _fresh_enough(published, freshness):
            continue
        video_id = _text(entry, f"{YT_NS}videoId")
        if not video_id:
            continue
        title = _text(entry, f"{ATOM_NS}title") or "YouTube video"
        author = _text(entry, f"{ATOM_NS}author/{ATOM_NS}name")
        group = entry.find(f"{MEDIA_NS}group")
        description = ""
        views = ""
        if group is not None:
            description = _text(group, f"{MEDIA_NS}description")
            stats = group.find(f"{MEDIA_NS}statistics")
            if stats is not None:
                views = stats.attrib.get("views", "")
        snippet_parts = []
        if author:
            snippet_parts.append(author)
        if views:
            snippet_parts.append(f"{views} views")
        if published:
            snippet_parts.append(published)
        if description:
            snippet_parts.append(description[:220].replace("\n", " "))
        result = SearchResult(
            title=title,
            url=f"https://www.youtube.com/watch?v={video_id}",
            snippet=" — ".join(snippet_parts),
            rank=len(results) + 1,
            source="youtube",
        )
        results.append(enrich_result(result))
        if limit and len(results) >= limit:
            break
    return results


def parse_ytdlp_entries(entries: list[dict], freshness: str | None = None, limit: int | None = None) -> list[SearchResult]:
    results: list[SearchResult] = []
    for item in entries:
        upload_date = item.get("upload_date") or ""
        published = ""
        if len(upload_date) == 8 and upload_date.isdigit():
            published = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:8]}T00:00:00+00:00"
        if not _fresh_enough(published, freshness):
            continue
        video_id = item.get("id") or ""
        url = item.get("webpage_url") or (f"https://www.youtube.com/watch?v={video_id}" if video_id else "")
        title = item.get("title") or "YouTube video"
        channel = item.get("channel") or item.get("uploader") or ""
        views = item.get("view_count")
        description = (item.get("description") or "").replace("\n", " ")[:220]
        snippet_parts = []
        if channel:
            snippet_parts.append(channel)
        if views is not None:
            snippet_parts.append(f"{views} views")
        if published:
            snippet_parts.append(published)
        if description:
            snippet_parts.append(description)
        results.append(enrich_result(SearchResult(
            title=title,
            url=url,
            snippet=" — ".join(snippet_parts),
            rank=len(results) + 1,
            source="youtube",
        )))
        if limit and len(results) >= limit:
            break
    return results


def _search_with_ytdlp(query: str, limit: int, freshness: str | None, timeout: float) -> tuple[list[SearchResult], dict]:
    if not shutil.which("yt-dlp"):
        raise RuntimeError("yt-dlp not installed")
    cmd = ["yt-dlp", f"ytsearch{limit}:{query}", "--dump-json", "--skip-download", "--no-warnings", "--no-playlist"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "yt-dlp failed")[-500:])
    entries = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    results = parse_ytdlp_entries(entries, freshness=freshness, limit=limit)
    return results, {"url": youtube_results_url(query), "provider": "yt-dlp", "count": len(results)}


def _first_text(obj: dict, path: list[str]) -> str:
    cur = obj
    for key in path:
        if not isinstance(cur, dict):
            return ""
        cur = cur.get(key)
    if isinstance(cur, dict):
        runs = cur.get("runs") or []
        if runs and isinstance(runs[0], dict):
            return runs[0].get("text") or ""
        return cur.get("simpleText") or ""
    return "" if cur is None else str(cur)


def _relative_time_fresh_enough(text: str, freshness: str | None) -> bool:
    if not freshness or not text:
        return True
    windows = {"1h": 1, "24h": 24, "7d": 24 * 7, "30d": 24 * 30}
    max_hours = windows.get(freshness)
    if max_hours is None:
        return True
    m = re.search(r"(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago", text.lower())
    if not m:
        return True
    value = int(m.group(1))
    unit = m.group(2)
    factors = {"second": 1 / 3600, "minute": 1 / 60, "hour": 1, "day": 24, "week": 24 * 7, "month": 24 * 30, "year": 24 * 365}
    return value * factors[unit] <= max_hours


def parse_youtube_html(html: str, limit: int | None = None, freshness: str | None = None) -> list[SearchResult]:
    # YouTube's initial data is huge JSON embedded in HTML. This lightweight
    # extractor avoids browser automation and is good enough for search cards.
    results: list[SearchResult] = []
    seen: set[str] = set()
    for match in re.finditer(r'"videoRenderer"\s*:\s*\{', html):
        start = match.end() - 1
        depth = 0
        end = start
        in_str = False
        esc = False
        for i in range(start, len(html)):
            ch = html[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
        try:
            item = json.loads(html[start:end])
        except Exception:
            continue
        video_id = item.get("videoId") or ""
        if not video_id or video_id in seen:
            continue
        seen.add(video_id)
        title = _first_text(item, ["title"]) or "YouTube video"
        channel = _first_text(item, ["ownerText"])
        views = _first_text(item, ["viewCountText"])
        published = _first_text(item, ["publishedTimeText"])
        if not _relative_time_fresh_enough(published, freshness):
            continue
        snippet_text = ""
        snippets = item.get("detailedMetadataSnippets") or []
        if snippets and isinstance(snippets[0], dict):
            snippet_text = _first_text(snippets[0], ["snippetText"])
        parts = [p for p in [channel, views, published, snippet_text] if p]
        results.append(enrich_result(SearchResult(
            title=title,
            url=f"https://www.youtube.com/watch?v={video_id}",
            snippet=" — ".join(parts),
            rank=len(results) + 1,
            source="youtube",
        )))
        if limit and len(results) >= limit:
            break
    return results


def _search_with_html(query: str, limit: int, timeout: float, freshness: str | None) -> tuple[list[SearchResult], dict]:
    url = youtube_results_url(query)
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 clawsearch/0.1"})
    with urlopen(req, timeout=timeout) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    results = parse_youtube_html(html, limit=limit, freshness=freshness)
    return results, {"url": url, "provider": "html", "count": len(results)}


def search(query: str, limit: int = 10, freshness: str | None = None, timeout: float = 30.0) -> tuple[list[SearchResult], dict]:
    try:
        return _search_with_ytdlp(query, limit=limit, freshness=freshness, timeout=timeout)
    except Exception as e:
        results, meta = _search_with_html(query, limit=limit, timeout=timeout, freshness=freshness)
        meta["yt_dlp_error"] = str(e)[:500]
        return results, meta
