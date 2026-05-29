from __future__ import annotations
import asyncio
import contextlib
import io
import json
import os
import subprocess
import sys
from ..models import FetchResponse


def _from_worker(url: str, timeout: int) -> FetchResponse | None:
    """Run Crawl4AI from an isolated Python env when configured.

    This avoids the current lxml dependency conflict between Scrapling and
    Crawl4AI while keeping the public UX as one ClawSearch app/container.
    """
    python = os.getenv("CLAWSEARCH_CRAWL4AI_PYTHON")
    if not python:
        candidate = "/opt/crawl4ai-venv/bin/python"
        if os.path.exists(candidate):
            python = candidate
    if not python:
        return None

    cmd = [python, "-m", "clawsearch.providers.crawl4ai_worker", url, "--timeout", str(timeout)]
    env = os.environ.copy()
    src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    env["PYTHONPATH"] = src_path + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    try:
        proc = subprocess.run(cmd, text=True, capture_output=True, timeout=max(10, timeout // 1000 + 20), env=env)
        if proc.returncode != 0:
            return FetchResponse(url=url, status=None, provider="crawl4ai", meta={"error": proc.stderr[-1000:] or proc.stdout[-1000:]})
        return FetchResponse.model_validate(json.loads(proc.stdout.strip().splitlines()[-1]))
    except Exception as e:
        return FetchResponse(url=url, status=None, provider="crawl4ai", meta={"error": f"worker failed: {type(e).__name__}: {str(e)[:500]}"})


async def extract_async(url: str, timeout: int = 60000) -> FetchResponse:
    worker_resp = _from_worker(url, timeout)
    if worker_resp is not None:
        return worker_resp

    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
    except Exception as e:
        return FetchResponse(url=url, status=None, provider="crawl4ai", meta={"error": f"crawl4ai unavailable: {e}"})

    browser_config = BrowserConfig(headless=True, verbose=False)
    run_config = CrawlerRunConfig(page_timeout=timeout)
    with contextlib.redirect_stdout(io.StringIO()):
        async with AsyncWebCrawler(config=browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)

    markdown = getattr(result, "markdown", None)
    if hasattr(markdown, "raw_markdown"):
        markdown = markdown.raw_markdown
    elif markdown is not None:
        markdown = str(markdown)
    html = getattr(result, "html", None) or getattr(result, "cleaned_html", None)
    status = getattr(result, "status_code", None) or (200 if getattr(result, "success", False) else None)
    return FetchResponse(
        url=getattr(result, "url", url) or url,
        status=status,
        text=None,
        markdown=markdown,
        provider="crawl4ai",
        meta={
            "success": bool(getattr(result, "success", False)),
            "error": getattr(result, "error_message", None),
            "html_chars": len(html or ""),
            "markdown_chars": len(markdown or ""),
        },
    )

def extract(url: str, timeout: int = 60000) -> FetchResponse:
    return asyncio.run(extract_async(url, timeout=timeout))
