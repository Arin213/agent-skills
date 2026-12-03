---
name: scrapling
description: Fetch and extract any web page with Scrapling — static fetch, headless browser for JS sites, CSS/XPath selection, JSON APIs, Cloudflare solving. Use when a page must be read that webfetch fails on, when a site renders client-side, when scraping a board or directory repeatedly, or when you need structured rows rather than prose. Triggers "scrape this", "read this page", "the site is JS", "extract the listings", "get every job on this page".
---

# Scrapling

Installed from GitHub (`D4Vinci/Scrapling`, v0.5.2) with all extras:
`patchright`, `playwright`, `browserforge`, `camoufox` browsers.

The console scripts are **not on PATH** — they land in your Python `Scripts/`
directory (`python -c "import sysconfig;print(sysconfig.get_path('scripts'))"`).
Note that `python -m scrapling install` fails; call the console script directly.

## First choice: the wrapper

```bash
python tools/page.py <url>                  # static -> markdown
python tools/page.py <url> --js             # headless render
python tools/page.py <url> --sel "h2 a"     # text of each match
python tools/page.py <url> --json           # parse body as JSON
python tools/page.py <url> --max 1200       # cap output
python tools/page.py <url> --js --wait ".job-card"
```

Prints clean text, caps at 3000 chars by default, silences Scrapling's INFO log,
exits 1 on failure. Prefer this over the CLI — same engine, no file litter.

## The CLI, when a file is wanted

```bash
scrapling extract get   <url> out.md          # static, markdown
scrapling extract fetch <url> out.html --network-idle --solve-cloudflare
scrapling extract post  <url> out.json -d '{"q":"x"}' -H "Content-Type: application/json"
scrapling shell                                # interactive console
```

Extension decides the format: `.html` raw, `.md` markdown, `.txt` text.

## Python API (v0.5.2 surface)

```python
from scrapling.fetchers import Fetcher, StealthyFetcher

page = Fetcher.get(url, timeout=30)                    # HTTP, TLS impersonation
page = StealthyFetcher.fetch(url, headless=True,        # real browser
                             network_idle=True, timeout=90000)

page.status          # 200
page.body            # bytes
page.html_content    # str
page.markdown        # METHOD on Response -> page.markdown()
page.json()          # parsed JSON
page.css("h2 a")     # Selectors
page.xpath("//h2//a")
page.get_all_text()
```

Selectors:

```python
rows = page.css(".job-card")
for r in rows:
    r.get_all_text()                  # text of the element
    r.attrib["href"]                  # attribute
str(page.css("a::attr(href)")[0])     # attribute selectors return Selector -> str() it
page.css("title::text")[0].text       # ::text returns Selector with .text
```

## Measured behaviour

| Case | Result |
|---|---|
| `Fetcher.get` on a docs site | 200 in ~0.2 s |
| `StealthyFetcher.fetch` same site | 200 in ~12 s — 60x slower, use only when needed |
| A job board search page, static | 279 KB, 6 KB text, **no listings** |
| Same page, headless | 441 KB, 6 KB text, **still no listings** — data arrives by XHR |

**Rule that came out of that:** a rendered page with no rows means the rows are in an
API, not the DOM. Grep the HTML for `/api/` paths and call them directly instead of
waiting longer. On that board it yielded a JSON endpoint that returns in 100 ms with
no browser at all.

## Gotchas

- **No `DynamicFetcher` in 0.5.2.** Only `Fetcher`, `StealthyFetcher`, and the session
  classes (`FetcherSession`, `StealthySession`, `AsyncFetcher`, `AsyncStealthySession`,
  `RemoteSession`). Older tutorials import `DynamicFetcher` and fail.
- **`page.markdown` is a method on `Response`, a property on `Selector`.** Calling the
  wrong one gives `TypeError: 'method' object is not subscriptable`.
- **`.css()` returns `Selectors`, not strings.** Attribute selectors must be `str()`d
  before comparison; comparing to a string silently yields zero matches.
- **Scrapling logs every fetch at INFO with its own formatter.** `logging.disable(
  logging.INFO)` must run *after* the fetcher import and *before* the call.
- `--js` needs the browsers from `scrapling install`. Without them,
  `StealthyFetcher` fails at launch, not at import.
- Windows console is cp1252 — keep scraped output ASCII or reconfigure stdout to UTF-8.

## When to use what

| Need | Tool |
|---|---|
| A normal page, prose or docs | `webfetch`, or `page.py` if it must be trimmed |
| Page behind JS, or a listing board | `page.py --js` |
| Site with a JSON API (most modern boards) | `page.py --json` on the API URL |
| Cloudflare interstitial | `page.py --js` then add `--solve-cloudflare` via CLI |
| Keyword job search across boards | `job-scan` skill, not this |
| Research answer, not raw page | a search API |
