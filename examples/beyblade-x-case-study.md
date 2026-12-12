# Case study: 爆旋陀螺 (Beyblade X)

A worked example of a real run, chosen because it is a **consumer-goods topic on Chinese-language platforms** — the case the bundled HN/GitHub collectors cannot reach, and the case that exposes a known scorer limitation.

- **Corpus:** [`beyblade-x-posts.json`](beyblade-x-posts.json) — 55 posts, LIHKG + PTT + Threads
- **Report:** [`beyblade-x-report.html`](beyblade-x-report.html)
- **Score:** **93/100 · Mostly organic · high confidence**

## Why this case is worth reading

The question "real or seeded?" has no single answer here, and the run shows why: **the ignition and the amplification were different things in different markets.**

**Taiwan — ignition was organic, with an identifiable single event.** A social-listening study by QSearch (53,306 posts, 2025-08 to 2026-08) traced the entire wave to one Threads post on 2026-02-17: a person mocked by a relative's child asking for "three beyblades strong enough to make a child cry, budget no limit." That post reached 179,487 likes. Daily mention volume that day was 13.4× the study-period average, and 9,177 of the 9,179 mentions came from that single thread and its replies. There was no ramp beforehand — the prior six months averaged 28.7 mentions/day, and the only earlier bump was an unrelated news story about a man stopped carrying a suitcase of beyblades. That is an organically viral shape, not a campaign.

**Hong Kong — genuine demand, plus confirmed top-down seeding.** The distributor was explicit. 萬信 (Mani Ltd) general manager 羅錦旺 told am730 that the sales strategy had long been "雙管齊下" (two-pronged): cartoons on ViuTV to reach children, *plus* KOL campaigns aimed at adults. He stated that KOL promotion was "the key factor" in the boom, that Mani was the first distributor to run KOL promotion for beyblades, that 游學修 was booked as a guest competitor in April 2026, and that Mani works with "STEM Sir" 鄧文翰 to place beyblades in schools under a STEAM framing. Toys"R"Us Hong Kong April sales were up 14× year over year.

Both are true at once. The joke went viral on its own; the distributor then spent money to widen and sustain it. Under this skill's vocabulary, that is **brand-coordinated promotion** and it should be named — but it is ordinary paid marketing, not astroturf. What the corpus does *not* contain is duplicate scripts, a sockpuppet cluster, or coordinated cross-platform copy.

## Signal breakdown

| Signal | Score | Metric | Reading |
|---|---|---|---|
| Near-duplicate phrasing | 0/2 | 0% of author pairs | Everyone wrote in their own voice |
| Creator concentration | 0/2 | top-3 authors = 12.7% | No dominant accounts |
| Cross-platform copy | 0/2 | 0 pairs | Nothing reposted across platforms |
| Engagement anomalies | 0/2 | none vs. median | — |
| Burst posting | 1/2 | 45.5% in densest 7 days | **Partly a sampling artifact — see caveats** |
| Disclosure absence | 0/2 | 0 promo-pattern posts | Promo lexicon matched nothing |
| Negative-signal absence | 0/2 | 0.655 | Criticism dominates engagement |

The criticism is visible and loud, which is itself evidence against a seeded reading. 18 of 55 posts (33%) complain about scalping, queues, or pricing, and those posts carry **71% of all likes** in the sample. "炒狗" (scalper dogs) is the dominant theme on LIHKG.

## What this case fixed: two scorer bugs

This is the reason the case is in the repo. Running it on the pre-fix scorer returned **86/100** for the wrong reasons and turned up two defects.

**1. The negative lexicon was beauty-shaped.** `score.py` shipped `浮粉`, `斑驳`, `漏液`, `irritation`, `glass skin`. Against this corpus it matched **2 of 55 posts carrying 0 of 119 likes**. The actual criticism — `炒價`, `黃牛`, `缺貨`, `排隊`, `插隊` — was invisible. Lexicons now live in [`skills/real-or-seeded/lexicons.json`](../skills/real-or-seeded/lexicons.json) and can be extended per category with `--lexicons FILE`.

**2. A lexicon miss was reported as maximum confidence, in the wrong direction.** The old rule was `0 if neg_visibility >= 0.08 else 1 if neg else 2`. When the lexicon matched *nothing*, `neg` was empty and the score became **2 of 2 — maximum "seeded-looking"**. The scorer could not distinguish "no criticism exists" from "no criticism in my vocabulary", and always guessed the more damning of the two. Because more seeded points means a *lower* organic score, this bias pushed the score **down**, toward a more seeded reading than the evidence supported — the opposite of a lenient failure. Absence in a sample of 10+ posts still scores 2, since a healthy conversation would almost certainly surface something; a thin sample now scores 1.

Together these move the case from 86 to **93**, with `negative_visibility` 0.0 → 0.655. Both are covered by regression tests. The band did not change, but the score did, and a user reading 86 would have been reading a number produced by a broken path rather than by the evidence.

## Caveats

- **Not a random sample.** Whole LIHKG/PTT threads were pulled, so posts cluster by thread date. The 45.5% `burst_posting` figure is substantially an artifact of that, not evidence of a coordinated push. Treat it as unreliable.
- **LIHKG dates are approximated.** The site exposes only relative ages ("4 個月前"); these were converted to the nearest month and are the weakest field in the corpus.
- **Engagement figures are not comparable across platforms.** LIHKG shows a net ± vote score, PTT shows 推/噓 counts, Threads shows raw likes. All three are recorded in the `likes` field. Cross-platform engagement findings are weak by construction.
- **Disclosure is unknown, not absent.** Whether any specific KOL post carried a paid-partnership label was not checkable. `disclosure_absence` scoring 0/2 reflects *no promo-pattern posts found*, not verified compliance.
- **No mainland coverage.** Xiaohongshu, Douyin, Instagram, and YouTube were not collected (login-walled or no collector). This is a Hong Kong / Taiwan read only.
- **The QSearch figures are a third party's study**, not independently verified. They are cited as context for the ignition shape, not fed into the score.
- **Posts are verbatim**, including profanity and slurs that appear in the originals.

## What would change the read

- Evidence that the 2026-02-17 Threads post was commissioned rather than spontaneous. That single post is the ignition point for the whole Taiwan wave; if it was seeded, the organic reading collapses.
- Undisclosed paid posts from the 游學修 / STEM Sir campaigns surfacing without labels.
- A duplicate-script cluster across KOL accounts — searched for, not found.

## Sources

- am730 distributor interview, 2026-06-10 — <https://www.am730.com.hk/財經/1035132/>
- QSearch social-listening study, 2026-08-19 — <https://www.qsearch.cc/blog/2026/08/beyblade-x/>
- LIHKG thread 4143440 — <https://lihkg.com/thread/4143440/page/1>
- PTT BaseballXXXX M.1776150208.A.7A1 — <https://www.ptt.cc/bbs/BaseballXXXX/M.1776150208.A.7A1.html>
- PTT BaseballXXXX M.1776688441.A.9B6 — <https://www.ptt.cc/bbs/BaseballXXXX/M.1776688441.A.9B6.html>
- PTT Stock M.1785846625.A.29B — <https://www.ptt.cc/bbs/Stock/M.1785846625.A.29B.html>
- Threads @gdsmilehktoy, @sung_shiou, @dlhashi_0105, @lau_ki_ki (URLs in the corpus file)
