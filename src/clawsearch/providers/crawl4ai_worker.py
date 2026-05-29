from __future__ import annotations

import argparse
import asyncio
import contextlib
import io
import json


async def extract_async(url: str, timeout: int = 60000) -> dict:
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
    except Exception as e:
        return {"url": url, "status": None, "provider": "crawl4ai", "meta": {"error": f"crawl4ai unavailable: {e}"}}

    try:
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
        return {
            "url": getattr(result, "url", url) or url,
            "status": status,
            "text": None,
            "markdown": markdown,
            "provider": "crawl4ai",
            "meta": {
                "success": bool(getattr(result, "success", False)),
                "error": getattr(result, "error_message", None),
                "html_chars": len(html or ""),
                "markdown_chars": len(markdown or ""),
            },
        }
    except Exception as e:
        return {"url": url, "status": None, "provider": "crawl4ai", "meta": {"error": f"{type(e).__name__}: {str(e)[:500]}"}}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--timeout", type=int, default=60000)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(extract_async(args.url, args.timeout)), ensure_ascii=False))


if __name__ == "__main__":
    main()
