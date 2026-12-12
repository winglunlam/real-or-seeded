---
name: real-or-seeded
description: "Assess whether product/brand/app buzz looks organic or seeded/coordinated. No API key to start: built-in Hacker News and GitHub collectors, user-supplied posts/imports, and agent web search; Reddit/YouTube/Xiaohongshu via optional unlocks only. Use when the user asks if hype, reviews, or social buzz around something is real, fake, sponsored, astroturfed, or 种草/软文. Produces an Organic Score (0-100) with an evidence-linked HTML report."
license: MIT
---

# real-or-seeded

Is this hype real, or was it seeded?

## Workflow

1. **Collect (no key first).** Start with the built-in no-key collectors and whatever the user supplies:
   ```bash
   python3 scripts/collect.py --hn "<topic>" --github "<topic>" --out posts.json
   python3 scripts/collect.py --import user-export.json --out posts.json
   ```
   Add posts your own web search finds (same fields: platform, author, date, text, likes, comments, URL). For consumer products, Reddit aggregator pages (sentiment breakdowns over hundreds of comments) are a high-value search target; treat search summaries as evidence/context, not as structured posts with comparable engagement numbers. Reddit/YouTube/Xiaohongshu are optional unlocks (see repo `docs/data-access.md`) — never claim coverage you did not actually collect. Aim for 20+ posts; state coverage plainly when a platform is thin, missing, or login-walled.

   **`--hn`/`--github` are the floor, not the answer.** They cover developer discourse only, and HN comment hits come back with `points: null`, so an HN-only corpus has **no engagement data at all** — `signal_platforms` is empty and 2 of the 7 signals cannot fire. For any consumer product, brand, or app, you must collect the social layer yourself before scoring. See **Collecting with agent web search** below.
2. **Save** posts as JSON: `{"posts": [{platform, author, date, text, likes, comments, url}, ...]}`, or a bare list. Only `text` is required; omit a field you did not observe rather than filling it with a zero.

3. **Score deterministically.** Run:
   ```bash
   python3 scripts/score.py posts.json --topic "<topic>" --html report.html
   # add category-specific vocabulary when the topic is not beauty/consumer-tech:
   python3 scripts/score.py posts.json --topic "<topic>" --lexicons my-terms.json --html report.html
   ```
   Do not invent scores. The script computes the 7 signals; you interpret them.
4. **Read the warnings before the score.** `score.py` emits `warnings`, and an empty `signal_platforms` or a `visibility_basis` of `posts` means signals did not run, not that they found nothing. If a warning fired, lead the report with it — a clean score over missing data must never be presented as a clean bill of health.
5. **Report.** Lead with the Organic Score, band, and one shareable finding. Then the evidence table (signal, score, example posts with links), coverage caveats, and what would change the verdict.

## Collecting with agent web search

The bundled collectors cannot reach consumer or Chinese-language social platforms, and that is where most "is this seeded?" questions live. Do not conclude a platform is unavailable because a raw API or `.json` endpoint failed — **test the rendered page first**. Reddit's `.json` blocks unauthenticated access, but its rendered pages scrape fine; treating it as gated produced two case studies with no engagement data and a meaningless 100/100.

Work in this order:

1. **Find threads with search, don't guess URLs.** Query for the topic plus scrutiny words (`"not worth"`, `overhyped`, `returned`, `regret`, `honest review`, `worth it`). Social threads are surfaced by search far more reliably than by constructing URLs.
2. **Mine the "related posts" block.** A rendered thread page lists sibling threads *with vote counts* (`60 upvotes· 87 comments`) even when the main listing strips them. One good landing page yields 20+ related threads with real engagement numbers. This is the highest-yield move available.
3. **Vote counts often survive in search snippets** when the rendered page hides them (`331 votes, 59 comments`). Harvest from search results, not only from page bodies.
4. **Scrape individual threads for comment text.** Rendered comment pages give author, date and verbatim text. Comment-level quotes are what let you judge whether criticism is specific.

**Record only fields you actually observed.** If your source gives no vote count, leave `likes` empty rather than `0` — `0` asserts "seen and had none", which silently disables engagement weighting. The same applies to `author`: use the real username, never the subreddit or channel. Filling author with `r/ninjacreami` inflated creator concentration and produced a wrong score in the Creami run.

**Engagement-bearing sources beat volume.** 36 posts with votes are worth more than 200 without: `confidence` counts only platforms that supplied engagement data, and `negative_visibility` needs likes to weight criticism.

## Rules

- Say "signals consistent with coordinated promotion", never "this account/post is fake".
- Disclosure you cannot check is **unknown**, not absent. Score provisionally and say so.
- Distinguish brand-coordinated promotion from third-party ecosystem monetisation (courses, templates, affiliate hustle around a product is not the brand seeding).
- Negative signals are weighted by visibility relative to praise, not mere existence.
- A launch/festival burst alone proves nothing; combinations of signals drive the verdict.
- Never fabricate post counts, dates, quotes, or engagement numbers. Cite sources.
- Respect platform terms and rate limits. No credential harvesting, no large-scale scraping.

## Signals (0 organic-looking, 2 seeded-looking)

Two conventions to keep straight, because the direction differs per signal:

- **Score convention:** signal `0` = organic-looking, `2` = seeded-looking. The Organic Score is `100 × (1 − points/14)`, so seeded points *lower* the score.
- **`negative_signal_absence` is inverted in meaning.** Its `0` means criticism was **visible**, `2` means criticism was **absent**. Read it as "how much skepticism the sample shows", not "how bad it looks".
- **A signal at `0` because its input was missing is not evidence.** `disclosure_absence` is forced to `0` when no promo post exists, and `engagement_anomalies` cannot fire without vote counts. Check `metrics` before treating a `0` as exculpatory.

Near-duplicate phrasing · burst posting · disclosure absence · creator concentration · engagement anomalies · negative-signal absence · cross-platform copy. See `references/methodology.md`.
