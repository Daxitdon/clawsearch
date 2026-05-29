#!/usr/bin/env bash
set -euo pipefail
web-router search "site:github.com scrapling" --quality google --limit 5 --json
web-router search "openclaw ai agent framework" --quality broad --limit 5 --json
web-router fetch "https://quotes.toscrape.com/" --json
web-router fetch "https://quotes.toscrape.com/" --provider crawl4ai --json
web-router health --json
