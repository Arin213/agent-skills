"""Fetch any URL and print it as compact text.

    python page.py <url>                     static fetch, markdown
    python page.py <url> --js                headless browser (JS sites)
    python page.py <url> --sel "h2 a"        text of every CSS match
    python page.py <url> --json              parse the body as JSON
    python page.py <url> --max 1500          cap the output (default 3000)

Exit 1 on network failure so callers can branch.
"""

import argparse
import json
import logging
import sys


def quiet():
    """Scrapling logs every fetch at INFO with its own formatter; mute it."""
    logging.disable(logging.INFO)
    for name in ("scrapling", "scrapling.fetchers"):
        lg = logging.getLogger(name)
        lg.setLevel(logging.WARNING)
        lg.propagate = False
        lg.handlers.clear()


def build():
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--js", action="store_true", help="render with a headless browser")
    p.add_argument("--sel", help="CSS selector; prints the text of each match")
    p.add_argument("--json", action="store_true", help="print the body as JSON")
    p.add_argument("--max", type=int, default=3000, help="output cap in chars")
    p.add_argument("--timeout", type=int, default=60)
    p.add_argument("--wait", help="CSS selector to wait for before reading (--js only)")
    return p.parse_args()


def main():
    a = build()
    try:
        if a.js:
            from scrapling.fetchers import StealthyFetcher

            quiet()
            kw = {"headless": True, "network_idle": True, "timeout": a.timeout * 1000}
            if a.wait:
                kw["wait_selector"] = a.wait
            page = StealthyFetcher.fetch(a.url, **kw)
        else:
            from scrapling.fetchers import Fetcher

            quiet()
            page = Fetcher.get(a.url, timeout=a.timeout)
    except Exception as e:
        print(f"FAILED {type(e).__name__}: {str(e)[:200]}")
        return 1

    status = getattr(page, "status", "?")
    if status != 200:
        print(f"HTTP {status} {a.url}")

    if a.json:
        out = json.dumps(page.json(), ensure_ascii=False)[: a.max]
    elif a.sel:
        rows = []
        for m in page.css(a.sel):
            raw = m.get_all_text() if hasattr(m, "get_all_text") else getattr(m, "text", "")
            t = " ".join((raw or "").split())
            if t:
                rows.append(t)
        out = "\n".join(rows)[: a.max]
    else:
        md = page.markdown
        md = md() if callable(md) else md
        out = (md or page.get_all_text() or "")[: a.max]

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(out.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
