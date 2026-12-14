# real-or-seeded

**Is this hype real, or was it seeded?**

An agent skill that checks whether the buzz around a product, brand, or app looks organic or coordinated — and shows its evidence. It produces an **Organic Score (0–100)**, a confidence rating, and a shareable HTML report.

No headline brand scores here: every number is scoped to the sample you collect, and the report always states sample size, platforms, and confidence so a score is never mistaken for a universal verdict.

**No API key to start.** v0.1 collects from Hacker News and GitHub with built-in no-key collectors, plus anything you paste or import (JSON/CSV) and whatever your agent finds via web search. Reddit/YouTube/Xiaohongshu are optional unlocks — see [`docs/data-access.md`](docs/data-access.md) for the honest per-platform picture.

## Install

With the [skills CLI](https://skills.sh):

```bash
npx skills add winglunlam/real-or-seeded
```

Requires Node 22.20+. Installs into `.claude/skills/real-or-seeded/` (or your agent's directory); add `-g` for all projects. Tested against this repo on 2026-12-12 — the CLI finds the skill in `skills/` automatically, so no subdirectory flag is needed.

Or manually: copy `skills/real-or-seeded/` into your agent's skills directory (e.g. `.claude/skills/`, `.codex/skills/`, `.cursor/skills/` — check your agent's docs).

Then ask your agent: *"Is the hype around [product] real or seeded?"*

## Quick start (no agent, just the scripts)

Requirements: Python 3.10+. No dependencies, no API key.

```bash
# 1. Collect posts about a topic (Hacker News + GitHub, no key)
python3 skills/real-or-seeded/scripts/collect.py --hn "Obsidian" --github "Obsidian" --out posts.json

# 2. Score them and render a report
python3 skills/real-or-seeded/scripts/score.py posts.json --topic "Obsidian" --html report.html

# 3. Or try the bundled synthetic demo (scores 36/100, Likely seeded)
python3 skills/real-or-seeded/scripts/score.py examples/sample-posts.json --topic "Example Serum" --html report.html

# Check which data tiers your machine can use
python3 skills/real-or-seeded/scripts/collect.py --diagnose
```

## How it works

```
collect ──► posts.json ──► score.py (deterministic) ──► Organic Score + HTML report
   ▲                                                        │
   └── HN / GitHub collectors · JSON/CSV import · agent web search
```

Collection is separated from scoring. The scorer is a deterministic script — **not** an LLM guessing — so the same posts always produce the same score, and it is fully testable offline.

Seven signals, each scored 0 (organic-looking) to 2 (seeded-looking):

| Signal | What it measures |
|---|---|
| Near-duplicate phrasing | Text similarity across different authors (EN + ZH) |
| Burst posting | Share of posts in the densest 7-day window |
| Disclosure absence | Promo-looking posts without disclosure terms (`#ad`, sponsored, 廣告, 合作 …) |
| Creator concentration | Share of posts from the top-3 authors |
| Engagement anomalies | Extreme like:comment ratios vs. sample median |
| Negative-signal absence | Negative posts weighted by visibility (likes), not mere existence |
| Cross-platform copy | Near-identical text spanning different platforms |

**Organic Score** = 100 × (1 − seeded points / 14). Bands: **<40 Likely seeded · 40–64 Mixed · ≥65 Mostly organic**. Samples under 10 posts return **Insufficient data** instead of a fake verdict, and every result carries a **confidence** rating (low / medium / high) based on sample size and platform coverage. Methodology and known limits: [`skills/real-or-seeded/references/methodology.md`](skills/real-or-seeded/references/methodology.md).

See [`examples/sample-report.html`](examples/sample-report.html) for the report format, and `examples/validation-samples.json` for the desk-research samples used to check that the scorer separates seeded-looking from organic-looking buzz.

## Real-world examples

Two runs on real corpora, one per language, showing what the tool can and cannot see.

| Example | Score | Confidence | What it demonstrates |
|---|---|---|---|
| **[爆旋陀螺 / Beyblade X](examples/beyblade-x-case-study.md)** | 93 · mostly organic | high · 55 posts, 3 platforms | Real demand plus *confirmed* paid KOL seeding, kept separate |
| **[Ninja CREAMi](examples/ninja-creami-case-study.md)** | 79 · mostly organic | low · 36 posts, Reddit | Real demand: large, critical, self-arguing community |

**Beyblade** is the strongest case because both readings are true at once: the Taiwan wave has a traceable organic ignition (one Threads post, 179K likes, 9,177 of that day's 9,179 mentions), while the Hong Kong distributor told a newspaper that paid KOL promotion was "the key factor" in its own market. The tool has to report both rather than pick a side.

**Ninja CREAMi** is the English counterpart, and the answer is that the hype is real. The community argues with itself at scale: 670 upvotes on "is it worth it?", a 218-comment demand for a brutally honest review, and 46 comments under a 7-upvote "should I buy this?". Criticism is specific — returned units, plastic threads in the mix, noise, bulk — which is what organic demand looks like and campaigns do not. The one thing the corpus cannot see is the TikTok affiliate layer where any seeding would live.

## Reliability

Every published case above is a regression test, and running them found six real bugs:

- **A lexicon miss scored maximum suspicion.** When no negative term matched, the scorer returned 2/2 "seeded-looking" — it could not distinguish "no criticism exists" from "no criticism in my vocabulary", and always guessed the damning reading. This pushed Beyblade to 86 instead of 93.
- **The negative lexicon was beauty-only** (`浮粉`, `斑驳`, `irritation`) and missed the scalping and pricing criticism carrying 71% of likes. Lexicons now live in [`lexicons.json`](skills/real-or-seeded/lexicons.json) and extend per category via `--lexicons`.
- **Criticism weighted by likes collapsed to zero** on engagement-free corpora, scoring a 22%-critical sample as having no criticism.
- **Confidence inflated by signal-free platforms.** Adding a GitHub issue tracker full of job ads raised confidence from low to medium while contributing to none of the seven signals. Platform coverage now counts only platforms that supplied engagement data.
- **Relevance filtering used OR, not AND**, so `--hn "West Country cider"` returned 93% geopolitics threads. Two-character terms were dropped, reducing `"Devin AI"` to `"Devin"`. Latin matching also had no word boundaries, so `"Creami"` matched inside `"screaming"` and filled an ice-cream sample with unrelated threads.
- **`sample-report.html` could not warn** about thin or engagement-free samples; warnings are now part of the score result and render into the report.

21 offline tests cover these fixes and pin both published case studies.

## Data sources (tiered, no key first)

| Tier | Method | Key? |
|---|---|---|
| 0 | Demo fixtures + import JSON/CSV you supply | No |
| 1 | **Built-in Hacker News + GitHub collectors** | No (`GITHUB_TOKEN` optional, raises rate limit) |
| 1 | Agent web search (incl. Reddit aggregator pages) | No |
| 2 | `yt-dlp` for YouTube | No, unofficial |
| 3 | Official APIs (YouTube free key, Reddit OAuth approval) | Free key / approval |
| 4 | Your own logged-in Xiaohongshu MCP/browser session | Your login |
| 5 | Hosted data APIs (ScrapeCreators, TikHub …) | Paid/free-tier key |

Tiers 0–1 are bundled in v0.1; 2–5 are documented unlocks, not bundled collectors. Details, per-platform reality check, and import format: [`docs/data-access.md`](docs/data-access.md).

**Coverage honesty:** Hacker News/GitHub are developer-audience sources. Consumer buzz (skincare, toys, fashion) mostly lives on Reddit/YouTube/Xiaohongshu/TikTok, so a score describes the sample collected — the report states sample size, platforms, and confidence, and the agent is instructed never to claim coverage it did not collect.

## Import format

JSON list, or `{"posts": [...]}`; CSV with the same columns works via `collect.py --import file.csv --out posts.json`.

```json
{"posts": [
  {"platform": "reddit", "author": "someone", "date": "2026-12-01",
   "text": "Tried it for a month, broke me out. Not worth it.",
   "likes": 42, "comments": 17, "url": "https://…"}
]}
```

Only `text` is required; missing fields lower fidelity and must be stated in the report.

## Language matters

Reports say *"signals consistent with coordinated promotion"* — never *"this account is fake"*. Disclosure that can't be checked (login-walled platforms) is **unknown**, not absent. Brand-coordinated promotion is distinguished from third-party ecosystem monetisation (affiliate hustle, scalpers, course sellers around a product are not automatically the brand seeding).

## Development

```bash
python3 -m unittest discover tests   # 21 tests, fully offline, no key
```

Tests cover the scorer (calibration, negative-absence semantics, lexicon overrides, confidence and platform coverage), relevance filtering, the HTML report (markup escaping, thin-sample warnings), the HN/GitHub collector parsers against fixture payloads, and both published case studies as regression fixtures. Live collectors are never run in CI. GitHub Actions runs the suite on push (`.github/workflows/test.yml`).

## Repo structure

```
skills/real-or-seeded/
  SKILL.md                  # agent instructions + workflow + rules
  lexicons.json             # EN/ZH promo, disclosure and negative terms
  scripts/collect.py        # tiered collectors: HN, GitHub, import, --diagnose
  scripts/score.py          # deterministic 7-signal scorer + HTML report
  references/methodology.md # scoring formula, signals, known limits
docs/data-access.md         # data tiers + per-platform reality check
examples/                   # two case studies + reports, synthetic demo, validation samples
tests/                      # 21 offline unit tests
```

## Status & roadmap

v0.1: deterministic scorer, HTML report, no-key HN + GitHub collectors, JSON/CSV import, confidence/Insufficient-data handling.

Roadmap: optional YouTube (yt-dlp/API) and Xiaohongshu (your own logged-in MCP) collectors · affiliate-share and resale-price evidence signals · account-age signal · disclosure unknown-vs-absent modelling · watchlist monitoring.

Known limits: lexicons have category bias (tuned on beauty/dev samples); engagement ratios are not comparable across platforms; burst detection needs a baseline span; scores describe buzz patterns, not product quality or individual accounts.

## License

MIT
