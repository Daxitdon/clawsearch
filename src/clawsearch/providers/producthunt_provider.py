from __future__ import annotations

from email.utils import parsedate_to_datetime
import re
from urllib.request import Request, urlopen
from typing import Any
from defusedxml import ElementTree as ET

from ..models import SearchResult
from ..quality import enrich_result

PRODUCTHUNT_FEED_URL = "https://www.producthunt.com/feed"


def producthunt_feed_url() -> str:
    return PRODUCTHUNT_FEED_URL


def _text(parent: Any, tag: str) -> str:
    child = parent.find(tag)
    return "" if child is None or child.text is None else child.text.strip()


def _clean_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _fresh_enough_pubdate(pubdate: str, freshness: str | None) -> bool:
    if not freshness:
        return True
    # Product Hunt feed is already recent. If parsing fails, keep rather than hide results.
    try:
        dt = parsedate_to_datetime(pubdate)
        from datetime import datetime, timedelta, timezone
        windows = {"1h": timedelta(hours=1), "24h": timedelta(days=1), "7d": timedelta(days=7), "30d": timedelta(days=30)}
        if freshness not in windows:
            return True
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt >= datetime.now(timezone.utc) - windows[freshness]
    except Exception:
        return True


def parse_producthunt_feed(xml_text: str, freshness: str | None = None, limit: int | None = None, query: str | None = None) -> list[SearchResult]:
    root = ET.fromstring(xml_text)
    results: list[SearchResult] = []
    entries = list(root.findall(".//item")) or list(root.findall(".//{http://www.w3.org/2005/Atom}entry"))
    for item in entries:
        title = _text(item, "title") or _text(item, "{http://www.w3.org/2005/Atom}title") or "Product Hunt launch"
        link = _text(item, "link")
        if not link:
            link_el = item.find("{http://www.w3.org/2005/Atom}link")
            link = "" if link_el is None else (link_el.attrib.get("href") or "")
        description = _clean_html(_text(item, "description") or _text(item, "{http://www.w3.org/2005/Atom}summary") or _text(item, "{http://www.w3.org/2005/Atom}content"))
        pubdate = _text(item, "pubDate") or _text(item, "{http://www.w3.org/2005/Atom}published") or _text(item, "{http://www.w3.org/2005/Atom}updated")
        if not _fresh_enough_pubdate(pubdate, freshness):
            continue
        if query:
            terms = [t for t in re.split(r"\s+", query.lower().strip()) if t]
            haystack = f"{title} {description}".lower()
            if terms and not any(t in haystack for t in terms):
                continue
        snippet = description
        if pubdate:
            snippet = f"{snippet} — {pubdate}" if snippet else pubdate
        result = SearchResult(title=title, url=link, snippet=snippet, rank=len(results) + 1, source="producthunt")
        results.append(enrich_result(result))
        if limit and len(results) >= limit:
            break
    return results


def search(query: str, limit: int = 10, freshness: str | None = None, timeout: float = 15.0) -> tuple[list[SearchResult], dict]:
    url = producthunt_feed_url()
    req = Request(url, headers={"User-Agent": "clawsearch/0.1 public search adapter"})
    with urlopen(req, timeout=timeout) as resp:
        xml_text = resp.read().decode("utf-8", errors="replace")
    results = parse_producthunt_feed(xml_text, freshness=freshness, query=query)
    return results[:limit], {"url": url, "count": len(results)}
