from __future__ import annotations
import asyncio, json, sys
import typer
from rich import print
from .router import WebRouter

app = typer.Typer(help="ClawSearch local web search/fetch router")

@app.command()
def search(query: str, limit: int = 10, quality: str = typer.Option("auto", help="auto|broad|google"), source: str | None = typer.Option(None, help="web|hn|github|reddit|producthunt|youtube"), freshness: str | None = typer.Option(None, help="1h|24h|7d|30d"), proxy: bool = False, force: bool = False, allow_stale: bool = False, ttl_seconds: int | None = None, json_out: bool = typer.Option(False, "--json")):
    """Search the web through routed providers."""
    router = WebRouter()
    resp = asyncio.run(router.search(query, limit=limit, quality=quality, use_proxy=proxy, force=force, allow_stale=allow_stale, ttl_seconds=ttl_seconds, freshness=freshness, source=None if source == "web" else source))
    if json_out:
        sys.stdout.write(json.dumps(resp.model_dump(), indent=2, ensure_ascii=False) + "\n")
        return
    print(f"[bold]Query:[/bold] {resp.query}")
    print(f"[bold]Providers:[/bold] {' -> '.join(resp.provider_chain)} | cache={resp.cache} blocked={resp.blocked}")
    for r in resp.results[:limit]:
        print(f"{r.rank}. [bold]{r.title}[/bold]\n   {r.url}\n   {r.snippet or ''}")

@app.command()
def fetch(url: str, js: bool = False, proxy: bool = False, provider: str = typer.Option("scrapling", help="scrapling|crawl4ai"), json_out: bool = typer.Option(False, "--json")):
    """Fetch a page with Scrapling."""
    router = WebRouter()
    resp = router.fetch(url, js=js, use_proxy=proxy, provider=provider)
    if json_out:
        sys.stdout.write(json.dumps(resp.model_dump(), indent=2, ensure_ascii=False) + "\n")
        return
    print(f"[bold]URL:[/bold] {resp.url} status={resp.status} provider={resp.provider}")
    print((resp.text or resp.markdown or '')[:4000])

@app.command()
def health(json_out: bool = typer.Option(False, "--json")):
    """Show provider health summary."""
    router = WebRouter()
    data = router.health.summary()
    if json_out:
        sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return
    for provider, rec in data.items():
        print(f"[bold]{provider}[/bold] ok={rec.get('last_ok')} successes={rec.get('successes',0)} failures={rec.get('failures',0)} blocked={rec.get('blocked',0)} last_results={rec.get('last_result_count')}")

if __name__ == "__main__":
    app()
