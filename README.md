# ClawSearch

Agent-ready metasearch, Google-style fallback, and page extraction — self-hosted.

ClawSearch is a small routing layer for AI agents. It does not try to replace SearXNG, Scrapling, Crawl4AI, or Playwright. It puts them behind one API/CLI with caching, provider health, and proxy fallback rules.

## Why

Agents need more than one search tool:

- broad free search
- Google-style SERP fallback
- page fetching
- Markdown/RAG extraction
- proxy retry when direct access fails
- provider health and cache TTLs

ClawSearch routes across tools instead of forcing one tool to do everything.

## Current routing

Search:
1. Cache
2. SearXNG for broad search
3. DDGS fallback
4. Scrapling direct for Google-style search
5. Scrapling + proxy if direct is blocked/weak and proxy env exists
6. Result quality pass: canonical URL dedupe, source-type classification, basic SEO/listicle rejection, quality score, and freshness filtering (`1h`, `24h`, `7d`, `30d`; X statuses use snowflake timestamps)

Fetch:
1. Scrapling HTTP fetch
2. Scrapling JS fetch with `--js`
3. Crawl4AI Markdown extraction with `--provider crawl4ai`

## Quick start: CLI

```bash
uv venv .venv
. .venv/bin/activate
uv pip install -e '.[search,dev]'
# Optional local Crawl4AI: install in a separate venv and set CLAWSEARCH_CRAWL4AI_PYTHON.
# Docker users do not need this; the image includes the isolated Crawl4AI env.

clawsearch search "site:github.com scrapling" --quality google --limit 5
clawsearch search "open source ai agents" --quality broad --limit 5
clawsearch fetch "https://quotes.toscrape.com/"
clawsearch fetch "https://quotes.toscrape.com/" --provider crawl4ai
clawsearch health
```

## Quick start: API

```bash
uv pip install -e '.[search]'
clawsearch-server
```

Then:

```bash
curl -s http://localhost:8787/health
curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"site:github.com scrapling","quality":"google","limit":5}'

curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"site:x.com agent launch","quality":"broad","freshness":"7d","limit":5}'

curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"agent search","source":"hn","freshness":"7d","limit":5}'

curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"agent sdk","source":"github","freshness":"30d","limit":5}'

curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"agent search","source":"reddit","freshness":"7d","limit":5}'

curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"ai","source":"producthunt","freshness":"7d","limit":5}'

curl -s http://localhost:8787/search \
  -H 'content-type: application/json' \
  -d '{"q":"ai agent tools","source":"youtube","limit":5}'
```

API endpoints:

- `GET /health`
- `POST /search`
- `POST /fetch`
- `POST /extract`
- OpenAPI docs: `GET /docs`

More docs:

- [API reference](docs/api.md)
- [Providers and routing](docs/providers.md)

## Docker Compose

```bash
cp .env.example .env
# optional: edit proxy env vars
docker compose up --build
```

Services:
- `clawsearch` on `localhost:8787`
- bundled `searxng` on `localhost:8888`

## Agent / OpenClaw usage

This repo includes `SKILL.md` so agents can learn when and how to use ClawSearch.

Recommended setup for OpenClaw-style agents:

1. Run ClawSearch as a local service:

```bash
docker compose up --build -d
curl -s http://localhost:8787/health
```

2. Install or copy the skill into your agent skills directory.

Generic copy example:

```bash
mkdir -p ~/.openclaw/skills/clawsearch
cp SKILL.md ~/.openclaw/skills/clawsearch/SKILL.md
```

If your OpenClaw install supports installing skills from a local path or Git repo, use that instead.

3. Ask the agent to use ClawSearch for web search/fetch/extraction. The skill points it at:

- `GET http://localhost:8787/health`
- `POST http://localhost:8787/search`
- `POST http://localhost:8787/fetch`
- `POST http://localhost:8787/extract`

Note: `SKILL.md` is an agent instruction file, not a full OpenClaw plugin. It teaches the agent to call the running ClawSearch service through normal HTTP/CLI tooling. A first-class OpenClaw plugin/tool wrapper can be added later.

## Proxy rule

Try direct first unless geo/proxy is explicitly required.

If direct fails due to block/CAPTCHA/timeout/empty/low-quality results, retry once with a mobile/residential proxy.

Do not rotate proxy every query. Prefer sticky sessions. Rotate only after block/403/429/sorry/timeout or after a small healthy budget.

Proxy env vars:

```bash
PROXY_HOST=
PROXY_PORT=
PROXY_USERNAME=
PROXY_PASSWORD=
```

## Cache rules

Cache search results with TTL, never forever:

- news/current/latest: ~1h
- SEO/ranking/SERP checks: ~4h
- general web search: ~24h
- docs/GitHub/reference: ~3d
- failed/CAPTCHA/empty: 5–10m



### Crawl4AI dependency note

Crawl4AI is supported without forcing users to run a second service.

Current PyPI versions conflict with Scrapling on `lxml` (`crawl4ai==0.8.6` requires `lxml<6`, while `scrapling==0.4.8` requires `lxml>=6.1`). ClawSearch handles this by keeping Crawl4AI in an isolated Python env and calling it behind the same CLI/API.

- Docker image: includes the isolated Crawl4AI env automatically.
- Local dev: install the main app with `.[search]`; if you want Crawl4AI locally, create a separate venv with Crawl4AI and set `CLAWSEARCH_CRAWL4AI_PYTHON=/path/to/crawl4ai-venv/bin/python`.

## Safety

Use ClawSearch for legitimate public data retrieval. Do not use it to bypass private/authenticated/access-controlled content. Do not send sensitive URLs to hosted providers without approval.

## Roadmap

- Provider cooldowns when blocked
- Rate limits/jitter per provider
- Selector/schema `extract` mode
- Crawl4AI quality benchmark command
- Optional MCP/OpenClaw skill
