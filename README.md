# agent-skills

Two skills I use every day, written as plain `SKILL.md` files for Claude Code,
Codex, and any other agent that reads a skill directory. Each one is a working
script plus the notes that stop you from rediscovering the same five bugs.

No framework, no dependencies beyond what each skill lists.

| Skill | What it does | Script |
|---|---|---|
| [`job-scan`](skills/job-scan/SKILL.md) | One command, five sources: Hacker News, Indeed, four remote-job APIs, and GitHub repos that just added a dependency. | `tools/jobscan.py` |
| [`scrapling`](skills/scrapling/SKILL.md) | Read any page — static, JS-rendered, or behind Cloudflare — as text, CSS selections, or JSON. | `tools/page.py` |

## Why these two

Most agent tooling assumes the answer is one API call away. Both of these exist
because it wasn't:

- **job-scan** exists because a job board and a *buyer signal* are different
  things. A repo whose `package.json` gained `remotion` last week and pushed
  code yesterday is a team building with the thing you sell, and no job board
  will ever show it to you.
- **scrapling** exists because a page that renders 441 KB of HTML and 6 KB of
  text with zero rows is not a slow page. It's a page whose data arrives by
  XHR. The skill documents the rule that came out of that: grep the HTML for
  `/api/` paths before you wait longer.

## Install

Drop the folders into your agent's skills directory. For OpenCode:

```
~/.config/opencode/skills/job-scan/SKILL.md
~/.config/opencode/skills/scrapling/SKILL.md
```

Put the scripts anywhere and point the paths in the `SKILL.md` at them, or keep
them next to the skills:

```
~/.config/opencode/tools/jobscan.py
~/.config/opencode/tools/page.py
```

## job-scan

```bash
python jobscan.py --terms "remotion" --days 14
python jobscan.py --terms "remotion,explainer video" --sources gh --limit 20
python jobscan.py --terms "ffmpeg" --json out/jobs.json
```

Real output, `--terms remotion --days 14 --sources gh`:

```
2026-11-30  gh   shadcn-labs/snapcn                730*  A shadcn registry of Remotion components for product demo videos
2026-11-28  gh   mattpocock/course-video-manager   957*  Course video manager
2026-11-27  gh   chenwr727/ShortDeck               259*  Turn any article URL into a publish-ready 1080x1920 short video
```

Those rows are not job postings. They are teams currently building with the
library — the strongest cold-outreach list you can get, because the dependency
proves the need before you say anything.

Sources: `hn` (Algolia), `indeed` (JobSpy), `feeds` (Remotive, Arbeitnow,
Jobicy, RemoteOK), `gh` (code search + repo metadata), `mero` (a regional board
with a public JSON API).

LinkedIn, Google Jobs, Glassdoor and ZipRecruiter are deliberately excluded:
without residential proxies they return HTTP 429. The code accepts them if you
add proxies yourself.

## scrapling

```bash
python page.py https://example.com                     # static -> markdown
python page.py https://example.com --js                # headless render
python page.py https://example.com --sel "h2 a"        # text of each CSS match
python page.py https://api.example.com/jobs --json     # parse body as JSON
python page.py https://example.com --max 1200          # cap output
```

Caps output at 3000 characters by default, silences the library's INFO logging,
and exits 1 on failure so an agent can branch on it.

The `SKILL.md` documents the v0.5.2 surface as measured, not as documented —
including that `DynamicFetcher` no longer exists, that `page.markdown` is a
method on a `Response` but a property on a `Selector`, and that `.css()`
returns `Selectors` rather than strings.

## Notes

Both scripts are single-file and standard-library-first. `jobscan.py` needs
`requests` and, for the `indeed` source, `python-jobspy`. `page.py` needs
`scrapling`. Everything else is optional.

MIT licensed. Steal what's useful.
