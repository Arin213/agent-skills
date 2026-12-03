"""jobscan - one command, many job sources, compact output.

Sources:
  hn      Hacker News via Algolia (free, no key, most reliable)
  indeed  Indeed via JobSpy (works from a residential IP; LinkedIn and Google
          return 429 without a proxy, so they are not enabled by default)
  feeds   Remotive, Arbeitnow, Jobicy, RemoteOK public JSON
  nepal   merojob.com keyword search (employment, not freelance)
  gh      GitHub repos that added "remotion" recently (buyer signal, not jobs)

Usage:
  python jobscan.py --terms "remotion,react video" --days 14
  python jobscan.py --sources hn,indeed --terms remotion --limit 20
  python jobscan.py --json out/jobs.json
"""

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def get(url, **kw):
    kw.setdefault("timeout", 25)
    kw.setdefault("headers", UA)
    return requests.get(url, **kw)


def clean(s, n=90):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s[:n]


def src_hn(terms, days, limit):
    since = int(time.time()) - days * 86400
    out = []
    for t in terms:
        for tag in ("story", "comment"):
            try:
                r = get("https://hn.algolia.com/api/v1/search_by_date",
                        params={"query": t, "tags": tag,
                                "numericFilters": f"created_at_i>{since}",
                                "hitsPerPage": limit})
                for h in r.json().get("hits", []):
                    title = h.get("title") or clean(h.get("comment_text", ""), 110)
                    blob = " ".join(str(h.get(k, "")) for k in
                                    ("title", "comment_text", "story_title")).lower()
                    if t.lower() not in blob:
                        continue
                    out.append({
                        "source": "hn",
                        "date": (h.get("created_at") or "")[:10],
                        "title": clean(title),
                        "org": clean(h.get("story_title") or h.get("author")),
                        "url": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                    })
            except Exception as e:
                print(f"  hn/{tag} {t}: {type(e).__name__}", file=sys.stderr)
    return out


def src_indeed(terms, days, limit):
    try:
        from jobspy import scrape_jobs
    except ImportError:
        print("  indeed: python-jobspy not installed", file=sys.stderr)
        return []
    out = []
    for t in terms:
        try:
            df = scrape_jobs(site_name=["indeed"], search_term=t, results_wanted=limit,
                             hours_old=days * 24, country_indeed="USA", verbose=0)
            for _, row in df.iterrows():
                blob = f"{row.get('title')} {row.get('description', '')}".lower()
                if not any(x.lower() in blob for x in terms):
                    continue
                out.append({
                    "source": "indeed",
                    "date": str(row.get("date_posted") or "")[:10],
                    "title": clean(row.get("title")),
                    "org": clean(f"{row.get('company')} - {row.get('location')}"),
                    "url": row.get("job_url") or "",
                })
        except Exception as e:
            print(f"  indeed {t}: {type(e).__name__} {str(e)[:80]}", file=sys.stderr)
    return out


FEEDS = [
    ("remotive", "https://remotive.com/api/remote-jobs", "jobs"),
    ("arbeitnow", "https://www.arbeitnow.com/api/job-board-api", "data"),
    ("jobicy", "https://jobicy.com/api/v2/remote-jobs", "jobs"),
    ("remoteok", "https://remoteok.com/api", None),
]


def src_feeds(terms, days, limit):
    out = []
    for name, url, key in FEEDS:
        try:
            d = get(url).json()
            items = d if key is None else d.get(key, [])
            for it in items:
                blob = json.dumps(it).lower()
                if not any(t.lower() in blob for t in terms):
                    continue
                out.append({
                    "source": name,
                    "date": clean(it.get("publication_date") or it.get("date") or it.get("created_at"), 10),
                    "title": clean(it.get("title") or it.get("position") or it.get("jobTitle")),
                    "org": clean(it.get("company_name") or it.get("company") or it.get("companyName")),
                    "url": it.get("url") or it.get("job_url") or it.get("slug") or "",
                })
        except Exception as e:
            print(f"  {name}: {type(e).__name__}", file=sys.stderr)
    return out


MERO = "https://api.merojob.com/api/v1/jobs/"


def mero_url(it):
    u = it.get("absolute_url") or it.get("url") or ""
    if u.startswith("http"):
        return u
    if not u:
        u = "/" + str(it.get("slug", "")) + "/"
    return "https://merojob.com" + u


def src_mero(terms, days, limit):
    """merojob.com public JSON API. Employment only - there is no Nepali freelance board."""
    out = []
    for t in terms:
        try:
            d = get(MERO, params={"q": t, "limit": 50}).json()
            for it in d.get("results", []):
                org = it.get("client") or {}
                if isinstance(org, dict):
                    org = org.get("org_name") or org.get("name") or ""
                out.append({
                    "source": "merojob",
                    "date": clean(it.get("posted_date") or it.get("posted_at"), 10),
                    "title": clean(it.get("title")),
                    "org": clean(org),
                    "url": mero_url(it),
                })
        except Exception as e:
            print(f"  merojob {t}: {type(e).__name__}", file=sys.stderr)
    return out


def src_gh(terms, days, limit):
    """Repos whose package.json gained the keyword recently = teams shipping with it.

    Code search has no date filter, so each hit's repo is checked for a recent push.
    """
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    names, out = [], []
    for t in terms:
        try:
            p = subprocess.run(
                ["gh", "api", "-X", "GET", "search/code",
                 "-f", f'q="{t}" filename:package.json', "-f", "per_page=30",
                 "--jq", ".items[].repository.full_name"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            for n in p.stdout.split():
                if n not in names:
                    names.append(n)
        except Exception as e:
            print(f"  gh search {t}: {type(e).__name__}", file=sys.stderr)

    for n in names[: limit * 3]:
        try:
            q = subprocess.run(
                ["gh", "api", f"repos/{n}",
                 "--jq", "[.pushed_at, .description, .html_url, .stargazers_count] | @tsv"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            pushed, desc, url, stars = (q.stdout.strip().split("\t") + ["", "", "", "0"])[:4]
            if pushed[:10] < since:
                continue
            out.append({"source": "gh", "date": pushed[:10],
                        "title": clean(desc or n), "org": f"{n} ({stars} stars)",
                        "url": url or f"https://github.com/{n}"})
        except Exception:
            continue
    return out


SOURCES = {"hn": src_hn, "indeed": src_indeed, "feeds": src_feeds, "gh": src_gh}
SOURCES["mero"] = src_mero


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--terms", default="remotion")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--sources", default="hn,indeed,feeds,gh")
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    terms = [t.strip() for t in a.terms.split(",") if t.strip()]
    names = [s.strip() for s in a.sources.split(",") if s.strip() in SOURCES]

    rows, seen = [], set()
    for n in names:
        print(f"[{n}]", file=sys.stderr)
        for r in SOURCES[n](terms, a.days, a.limit):
            if not r["url"] or r["url"] in seen:
                continue
            seen.add(r["url"])
            rows.append(r)

    rows.sort(key=lambda r: r["date"], reverse=True)
    for r in rows:
        print(f"{r['date']:<10} {r['source']:<9} {r['title']}")
        print(f"{'':<10} {'':<9} {r['org']}")
        print(f"{'':<10} {'':<9} {r['url']}")
    print(f"\n{len(rows)} results, {a.days}d window, terms: {', '.join(terms)}")

    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)
        print(f"wrote {a.json}")


if __name__ == "__main__":
    main()
