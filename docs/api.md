# API reference

ClawSearch runs as a small HTTP service, usually on `localhost:8787`.

## Health

```bash
curl -s http://localhost:8787/health
```

Use this before agent workflows to confirm the service and configured providers are reachable.

## Search

Endpoint:

```text
POST /search
```

Common request fields:

- `q`: search query string
- `source`: optional source-specific provider, for example `hn`, `github`, `reddit`, `producthunt`, or `youtube`
- `quality`: optional quality mode, usually `broad` or `google`
- `freshness`: optional freshness window: `1h`, `24h`, `7d`, `30d`
- `limit`: maximum number of results

Broad search:

```bash
curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"open source ai agents","quality":"broad","limit":5}'
```

GitHub search:

```bash
curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"agent sdk","source":"github","freshness":"30d","limit":5}'
```

Hacker News search:

```bash
curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"agent memory","source":"hn","freshness":"7d","limit":5}'
```

## Fetch

Endpoint:

```text
POST /fetch
```

Fetch retrieves page content through the configured fetch provider.

```bash
curl -s http://localhost:8787/fetch \
  -H 'content-type: application/json' \
  -d '{"url":"https://quotes.toscrape.com/"}'
```

## Extract

Endpoint:

```text
POST /extract
```

Extract is for cleaned Markdown/RAG-style page extraction.

```bash
curl -s http://localhost:8787/extract \
  -H 'content-type: application/json' \
  -d '{"url":"https://quotes.toscrape.com/","provider":"crawl4ai"}'
```

## OpenAPI

Interactive docs are available when the server is running:

```text
GET /docs
```

## Error handling

Agent callers should:

1. Check `/health` first.
2. Use source-specific search when the corpus matters.
3. Retry with lower `limit` or broader `freshness` if a provider returns too few results.
4. Fall back to broad search if a source-specific provider is degraded.
5. Never treat empty search results as proof that something does not exist.
