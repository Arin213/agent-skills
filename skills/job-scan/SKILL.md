---
name: job-scan
description: Scan job boards and buyer signals for a keyword in one command, with compact output. Covers Hacker News (Algolia), Indeed (JobSpy), four free remote-job APIs, and GitHub repos that just added a dependency. Use when hunting contracts, checking whether a niche has live demand, finding companies shipping with a specific library, or refreshing a job watcher. Triggers: "scan jobs", "any Remotion jobs", "who is hiring for X", "job watcher", "find contracts", "buyer signals".
---

# job-scan

One script, one command, many sources. Location: `tools/jobscan.py`.

```
python tools/jobscan.py --terms "remotion,react video" --days 14
python tools/jobscan.py --sources hn,indeed --terms remotion --limit 20
python tools/jobscan.py --json out/jobs.json
```

Defaults: `--terms remotion`, `--days 14`, `--limit 10`, `--sources hn,indeed,feeds,gh,mero`.

## Sources and what each is actually good for

| source | backend | good for | limits |
|---|---|---|---|
| `hn` | `hn.algolia.com/api/v1/search_by_date` | hiring comments, "Seeking freelancer" threads, discussion of the keyword | free text search, so it also returns non-jobs; filter by eye |
| `indeed` | `python-jobspy` (MIT) | the only JobSpy board that works without a proxy from a residential IP | titles are noisy — the script post-filters on title + description |
| `feeds` | Remotive, Arbeitnow, Jobicy, RemoteOK JSON | zero-auth sanity check on remote demand | small feeds; often zero hits for niche keywords |
| `gh` | GitHub code search + repo metadata | **buyer signal**: repos whose `package.json` gained the keyword and that pushed within the window | needs `gh` auth; ~1 API call per candidate repo |
| `mero` | a regional board's public JSON API | local demand only — employment, never gigs | small board; expect single digits |

## Deliberately not included

- **LinkedIn, Google Jobs, Glassdoor, ZipRecruiter** via JobSpy: they return HTTP 429 without proxies. `site_name` accepts them if you ever add `proxies=[...]`.
- **JS-rendered boards without an API** — the page returns markup and no rows, so a scraper needs a browser and still yields nothing useful. Find the API instead; see the `scrapling` skill for the rule.

## Reading the output

Three lines per hit: date + source, title, org, url. Sorted newest first, deduped by URL.

- `gh` rows are not jobs. They are teams currently building with the library — the strongest cold-outreach list available, because the dependency proves the need before you say anything.
- `indeed` rows worth opening are the ones whose title contains the keyword or "freelance"/"contract".
- `hn` rows with `item?id=` are threads; open them before replying, and reply in-thread rather than by email.

## Adding a source

Add a function `src_x(terms, days, limit) -> list[dict]` returning
`{source, date, title, org, url}`, then register it in `SOURCES`. Everything else
(sorting, dedupe, printing, JSON) is already handled.

## Things that look like bugs but are not

- **`gh` returns repos you have never heard of with 2 stars.** That is the filter working. A 2-star repo with a fresh dependency is a person with a problem; a 900-star repo is a company with a budget. Sort by stars only after you have looked at push dates.
- **`feeds` returns zero rows for a niche term.** Four small remote-job feeds are not a market survey. Zero there means nothing about demand.
- **`hn` matches on comment text.** A thread discussing the library is not a hiring thread, but it is often the best place to answer a question in public.
