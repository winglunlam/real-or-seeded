# Data access: no API key required to start

`real-or-seeded` separates **collectors** (get posts) from the **scorer** (deterministic, offline, testable). The scorer never needs an API key. Collectors are tiered — start at Tier 0, unlock more only if you want better coverage. This is the same progressive-unlock pattern last30days uses.

| Tier | Method | Key needed | Coverage |
|---|---|---|---|
| 0 | Demo fixtures + import JSON/CSV you supply | No | Testing, demos, pasted links/text |
| 1 | **Built-in Hacker News + GitHub collectors** (`collect.py --hn/--github`) | No (GitHub search unauthenticated is rate-limited; `GITHUB_TOKEN` optional) | Dev/product buzz, structured, testable offline via parser fixtures |
| 1 | **Agent web search** collects public pages into `posts.json` | No (uses host agent's search) | Broad; the practical route to consumer/social platforms. Engagement numbers vary by surface — see per-platform notes |
| 2 | `yt-dlp` for YouTube metadata/captions/comments | No | YouTube; may break / IP-blocked on servers |
| 3 | Official APIs: YouTube Data API (free quota), Reddit OAuth (approval) | Free key / approval | Stable, structured |
| 4 | Logged-in session: Xiaohongshu via local `xiaohongshu-mcp` / browser plugin | Your own login | Xiaohongshu/Douyin; disclosure labels checkable |
| 5 | Hosted data APIs (e.g. ScrapeCreators, TikHub) | Paid/free-tier key | TikTok/Instagram/X etc. |

## Reality check per platform (checked 2026-12-12)

- **Reddit:** unauthenticated `.json` returns a block page; do not build on anonymous JSON.
  **Rendered pages do scrape, and this is the practical route** (verified 2026-12-12):
  subreddit listings (`/r/<sub>/top/?t=year`) give titles, authors, dates and permalinks;
  thread pages (`/r/<sub>/comments/<id>/...`) give author, date and verbatim comment text.
  Two catches: rendered listings omit vote counts for ordinary posts, and comment rows carry
  none at all. Vote counts survive in two places — the **"related posts" block** on any
  thread page (`60 upvotes· 87 comments`), and **Google's index** of the same pages
  (`331 votes, 59 comments`). Harvest those rather than treating Reddit as unavailable.
  Low-volume builds may use Tier 3 (OAuth) for guaranteed scores.
- **YouTube:** Data API v3 is free (10,000 units/day default; most reads 1 unit, search capped separately) but needs a Google Cloud API key. `yt-dlp` needs no key for metadata/captions but is unofficial and can be IP-blocked.
- **Xiaohongshu:** no public API for this; practical route is a locally running logged-in MCP/browser session (Tier 4), or user-supplied exports (Tier 0/1). Disclosure status stays "unknown" without it.

## Testing without any key

- Scorer: unit tests on fixtures (`python3 -m unittest discover tests`) — fully offline, runs in CI.
- Collectors: parser contract tests against sample HN/GitHub payloads (`tests/test_collect.py`); live collectors are never run in CI.
- Demo: `python3 skills/real-or-seeded/scripts/score.py examples/sample-posts.json --topic Demo --html report.html`
- Diagnose what your machine can access: `python3 skills/real-or-seeded/scripts/collect.py --diagnose`

## Import format

JSON list, or `{"posts": [...]}`; CSV with the same columns also works via `collect.py --import file.csv --out posts.json`.
Fields: `platform, author, date, text, likes, comments, url` (only `text` is required; missing fields lower fidelity and must be stated in the report).
