# Methodology

Organic Score = 100 × (1 − seeded points / 14). Bands: <40 Likely seeded, 40–64 Mixed, ≥65 Mostly organic. Samples under 10 posts return Insufficient data; confidence is low (n<20 or single platform), medium (n<50), or high.

| Signal | What the script measures |
|---|---|
| Near-duplicate phrasing | Pairwise text similarity (token Jaccard, EN + ZH characters) across different authors |
| Burst posting | Share of posts in the densest 7-day window vs. the full sample span |
| Disclosure absence | Promo-looking posts without disclosure terms (EN/ZH lexicon in score.py) |
| Creator concentration | Share of posts from the top-3 authors |
| Engagement anomalies | Posts with extreme like:comment ratios vs. sample median |
| Negative-signal absence | Share of posts containing negative terms, weighted by likes vs. praise |
| Cross-platform copy | High-similarity pairs spanning different platforms |

Known limits: lexicons have category bias; engagement ratios are not comparable across platforms; disclosure unknown-vs-absent is not yet modelled separately; login-walled disclosure/account data; burst needs a baseline span; affiliate-share, resale-price, and account-age signals are manual/roadmap. Scores describe buzz patterns in the collected sample, not individual accounts or product quality. HN/GitHub samples skew developer-audience; consumer topics need agent-search/import supplementation.

**Lexicons.** Terms live in `lexicons.json` and extend per category via `score.py --lexicons FILE`. The bundled negative list mixes product-dissatisfaction terms with hype-scepticism terms (overhyped, scalper, 智商稅, 割韭菜), because for a buzz-authenticity question visible scepticism is evidence in its own right. A lexicon that matches nothing cannot distinguish "no criticism exists" from "no criticism in my vocabulary", so absence only scores maximum (2) when the sample has 10+ posts; thin samples score 1. Matching is case-insensitive substring, not word-boundary.

**Engagement sparsity.** Hacker News comment hits carry `points: null`, so HN samples generally report no engagement. When a sample holds fewer than 5 likes in total, `negative_visibility` falls back to the unweighted share of critical posts and `metrics.visibility_basis` reports `posts` rather than `likes`; the likes-weighted ratio would be `0/0` and previously scored criticism as absent. `engagement_anomalies` stays blind in this situation and should be read as unknown, not as zero.

**Platform coverage.** `confidence` counts only platforms that contributed engagement data (`signal_platforms`). Adding an issue tracker whose rows carry no votes raises the platform count without adding information; this is reported separately from the raw `platforms` list so the gap is visible.

**Relevance filtering.** `collect.py` keeps a post only when it contains *every* significant query term (AND), and keeps 2-character terms. Both matter in practice: OR-matching made `--hn "West Country cider"` return 93% geopolitics threads matching on "country", and dropping 2-char terms silently narrowed `--hn "Devin AI"` to a match on "Devin" alone, admitting unrelated projects.
