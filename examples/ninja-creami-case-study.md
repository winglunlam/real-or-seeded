# Case study: Ninja CREAMi

The English-language counterpart to the [Beyblade case](beyblade-x-case-study.md). Same question, different market.

- **Corpus:** [`ninja-creami-reddit-posts.json`](ninja-creami-reddit-posts.json) — 36 posts, Reddit
- **Report:** [`ninja-creami-report.html`](ninja-creami-report.html)
- **Score:** **79/100 · Mostly organic · low confidence**

## Answering the question

**The hype is real.** The Creami has a genuinely large, argumentative, self-sustaining user community, and the corpus shows the two things that distinguish organic demand from a campaign: people arguing about whether it is worth buying, and people complaining about it specifically.

The skeptical threads are large and not suppressed. Among the highest-engagement threads in the sample:

| Thread | Votes | Comments |
|---|---|---|
| "Wondering if the Ninja Creami deluxe is worth it?" | 670 | 348 |
| "Thoughts on the Ninja Creami?" | 224 | 419 |
| "Can someone give brutally honest review of the creami" | 136 | 218 |
| "Do I buy the ninja creami" | 7 | **46** |

A campaign does not produce a 46-comment pile-on under a 7-upvote "should I buy this?" post, or a 218-comment demand for an honest review.

The criticism is specific and physical, not vague disappointment:

> "I actually bought a Creami and returned it. I didn't think it was worth it because I had previously gotten extremely similar results using my…"

> "Ours randomly scores the sides of the cups and creates plastic threads it distributes throughout your preferred mix like hairs in a biscuit."

> "I have one and honestly, there's pros and cons… the machine is bulky and VERY loud. The other thing is that the pint has to be frozen for 24 hours before you can spin it."

And the enthusiasm is specific in the same way — which matters, because vague enthusiasm is what seeding produces:

> "I honestly have nothing to say for myself except this is the greatest ice cream I've ever tasted and also I'm sorry for what I've done."

> "I can't eat solid foods. When my family took me out for my birthday and the waiter brought me a piece of cake with a candle in it, I took that sucker home and made a Creami out of it!!"

## What the score cannot tell you

**This sample cannot answer the disclosure question, which is where seeding actually lives.**

The Creami's amplification is widely understood to run through TikTok Shop affiliate videos, where creators earn commission. That is exactly the third-party monetisation the skill is built to distinguish from brand seeding — and this corpus does not contain it. Reddit text posts carry no affiliate links, no sponsor reads, and no `#ad` labels.

So `disclosure_absence` scoring 2/2 is **absence of evidence, not evidence of absence**. One post in the sample ("Game changer if you want to make homemade, low calorie ice cream") trips the `game changer` promo term with no disclosure attached, which zeroes this signal by itself — `undisclosed_promo_ratio: 1.0` off a single match. That is a thin basis for the harshest signal in the set.

To answer the seeding half of the question you would need the TikTok/Instagram layer: who is posting, whether they disclose affiliate status, how concentrated the creator set is. None of that is in this corpus.

## Two bugs this run found in the data collection

**1. Reddit is not gated — I was wrong about that.** Earlier I reported Reddit as blocking access and used that to justify a corpus with no engagement data. Reddit's rendered pages are scrapable: subreddit listings give titles, authors and permalinks, and comment pages give authors, dates and comment text. What the rendered pages *hide* is vote counts — but Google's index of those same pages carries them ("331 votes, 59 comments"), which is where the figures above come from.

**2. Authors must be real authors.** A first pass recorded the subreddit name as the "author" (`r/ninjacreami` ×10), which pushed `creator_concentration` to 1/2 and dragged the score to **57** on an entirely fictional basis. Fixed, that signal correctly reads 0/2 at an 8.3% top-3 share.

## The honest range, and why it is wide

The same corpus scores between **71 and 79** depending on one lexicon judgement: whether phrases like "worth it?" and "honest review" count as criticism or as people *asking for* criticism.

| Lexicon choice | Score | `negative_visibility` |
|---|---|---|
| question terms counted as criticism | 79 | 0.244 |
| question terms excluded | 71 | 0.000 |

Both are defensible and they differ by 8 points, because 24% of the sample's likes sit on titles that ask whether the thing is worth buying. This is the real precision limit of a keyword scorer on a question-shaped corpus — the words of a skeptic and the words of someone seeking a skeptic are identical. Report the range, not a point.

## Caveats

- **Single platform, `confidence: low`.** Reddit only; cross-platform signals could not run.
- **Vote counts are point-in-time snapshots** from a search index, not a live API, and cannot be re-verified.
- **Dates for post rows are approximate**, derived from relative ages ("2y") at collection time.
- **Comment rows carry no vote counts**, so they contribute text but no engagement weight.
- **The sample is mostly the enthusiast subreddit.** r/ninjacreami is self-selected for owners; the general-population "is this overhyped" view is under-represented by construction.

## Sources

- Reddit rendered pages and Google's index of them, collected 2026-12-12
- Per-post permalinks are recorded in the corpus file
