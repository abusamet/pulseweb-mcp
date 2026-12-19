<p align="center"><img src="assets/banner.svg" alt="pulseweb-mcp" width="100%"></p>

# pulseweb-mcp

**Real-time web intelligence MCP server: fetch, extract, summarize, monitor changes** — zero-dependency, 100% local-first, built for AI agents (Claude, Cursor, Codex and any MCP client).

![CI](https://github.com/abusamet/pulseweb-mcp/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-C9A227.svg)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0B1F3A.svg)

## Why this exists
Agents need fresh web context, but raw HTML burns tokens and naive scrapers break. PulseWeb streams pages through a TTL cache, extracts clean article text, summarizes and scores sentiment locally, pulls prices/links/tables/feeds, and watches pages for changes with diffs — zero dependencies, SSRF-guarded.

## Install
```bash
pip install git+https://github.com/abusamet/pulseweb-mcp.git
pulseweb-mcp demo
```

## MCP client config
```json
{"mcpServers": {"pulseweb-mcp": {"command": "pulseweb-mcp", "args": ["serve"]}}}
```

## Tools
| Tool | What it does |
|---|---|
| `fetch_url` | Streaming fetch with TTL cache, size cap, SSRF guard |
| `extract_article` | Readability-style title/text/metadata extraction |
| `summarize` | Extractive AI-style summary (TF-IDF sentence ranking) |
| `keywords` | Keyword + keyphrase extraction |
| `sentiment` | Lexicon sentiment with confidence |
| `extract_prices` | Prices/currencies incl. Tk/BDT, $, €, £ |
| `extract_links` | Links with anchor text, internal/external split |
| `extract_tables` | HTML tables → JSON rows |
| `parse_rss` | RSS/Atom feed parsing |
| `parse_sitemap` | Sitemap URL extraction |
| `watch_add` / `watch_check` / `watch_list` / `watch_remove` | Change monitoring with unified diff |
| `diff_text` | Line diff + similarity ratio |
| `robots_check` | robots.txt allow/deny check |
| `cache_stats` / `cache_clear` | Fetch cache control |


## CLI
```bash
pulseweb-mcp tools
pulseweb-mcp demo
pulseweb-mcp call <tool> --args '{}'
```

## Development
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

MIT © 2026 Abu Samet Ibna Haque
