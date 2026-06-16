# Providers and routing

ClawSearch exposes one search API while routing to source-specific providers when the caller asks for them.

## Broad web search

Use this when you want general web results and do not care which backend wins.

Route:

```json
{
  "q": "open source ai agents",
  "quality": "broad",
  "limit": 5
}
```

Routing order:

1. Cache
2. SearXNG
3. DDGS fallback
4. Scrapling direct fallback
5. Scrapling with proxy, only when direct access is blocked/weak and proxy env exists

## Source-specific search

Use `source` when the caller wants a specific corpus.

Supported sources:

- `hn` — Hacker News Algolia search
- `github` — GitHub repository search
- `reddit` — Reddit post search through public search surfaces
- `producthunt` — Product Hunt RSS/search surfaces
- `youtube` — YouTube feed/search surfaces
- `x` — X/Twitter URL normalization and freshness support when results contain X status URLs

Example:

```bash
curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"agent sdk","source":"github","freshness":"30d","limit":5}'
```

## Freshness

Supported values:

- `1h`
- `24h`
- `7d`
- `30d`

Freshness behavior is provider-dependent:

- X status URLs use snowflake timestamps when available.
- GitHub narrows via API qualifiers and then locally filters timestamps for stricter windows such as `1h`.
- HN uses Algolia date-oriented endpoints.
- Providers without precise timestamps may return best-effort fresh results and rely on ranking/QC.

## Quality pass

After providers return candidates, ClawSearch applies a quality pass:

- canonical URL dedupe
- source-type classification
- low-signal SEO/listicle rejection
- freshness filtering
- quality scoring

The goal is not to hide all weak results. The goal is to keep agent workflows from wasting context on obvious junk.

## Proxy behavior

ClawSearch tries direct access first.

Proxy retry is only used after signs of block/weakness such as:

- `403`, `429`, CAPTCHA, or search-provider sorry pages
- timeout
- empty results where results are expected
- low-quality result set

Do not rotate proxies per query. Prefer sticky sessions and rotate only after failures or a small healthy request budget.

## Adding a provider

1. Add a provider module under `src/clawsearch/providers/`.
2. Return normalized `SearchResult` objects.
3. Keep network timeouts bounded.
4. Add tests for URL construction, parsing, freshness, and error handling.
5. Wire the provider into the search router.
6. Update this file and README examples.

Provider code must stay generic. Do not add private workflows, chat IDs, webhooks, customer names, or business-specific ranking logic to this repository.
