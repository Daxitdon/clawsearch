---
name: clawsearch
description: Use ClawSearch for self-hosted agent web search, Google-style SERP fallback, page fetching, and Markdown extraction. Trigger when a user asks to search the web through ClawSearch, fetch/extract a webpage, diagnose ClawSearch/SearXNG/Scrapling/Crawl4AI routing, or use a local search-router instead of hosted search APIs.
---

# ClawSearch

ClawSearch is a local/self-hosted search and extraction router for agents.

Use it when you need:
- broad web search through SearXNG/DDGS
- Google-style search fallback through Scrapling
- page fetches through Scrapling
- Markdown/RAG extraction through Crawl4AI
- cache/provider-health aware routing
- optional proxy retry via environment variables

## Preferred usage

If ClawSearch is running as a service:

```bash
curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"site:github.com scrapling","quality":"google","limit":5}'

curl -s http://localhost:8787/fetch \
  -H 'content-type: application/json' \
  -d '{"url":"https://example.com/","provider":"scrapling"}'

curl -s http://localhost:8787/fetch \
  -H 'content-type: application/json' \
  -d '{"url":"https://example.com/","provider":"crawl4ai"}'
```

If using the CLI from the repo/env:

```bash
clawsearch search "open source ai agents" --quality broad --limit 5 --json
clawsearch search "site:github.com scrapling" --quality google --limit 5 --json
clawsearch fetch "https://example.com/" --json
clawsearch fetch "https://example.com/" --provider crawl4ai --json
clawsearch health --json
```

## Routing guidance

- Use `quality: broad` for normal web discovery; it tries SearXNG/DDGS first.
- Use `quality: google` for Google-style SERP needs; it uses Scrapling direct and optional proxy retry.
- Try direct first unless the user explicitly needs proxy/geo behavior.
- Do not hardcode proxy credentials. Use env vars only: `PROXY_HOST`, `PROXY_PORT`, `PROXY_USERNAME`, `PROXY_PASSWORD`.
- Treat empty/CAPTCHA/timeout results as weak and retry once with configured proxy if appropriate.

## Safety

Use ClawSearch for legitimate public data retrieval. Do not use it to bypass private/authenticated/access-controlled content, paywalls, or bot protections. Do not paste secrets or private URLs into hosted/public services.

## Troubleshooting

- Check service: `curl -s http://localhost:8787/health`.
- Check Docker: `docker compose ps` and `docker compose logs clawsearch`.
- If Crawl4AI fails in Docker, verify the image was built with browser deps; the repo Dockerfile uses isolated Crawl4AI env plus Playwright `--with-deps`.
- If local `.[search,extract]` install fails, that is expected with current upstream deps; use `.[search]` and Docker for Crawl4AI, or a separate local Crawl4AI venv via `CLAWSEARCH_CRAWL4AI_PYTHON`.
