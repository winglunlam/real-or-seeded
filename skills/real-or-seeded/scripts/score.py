#!/usr/bin/env python3
"""real-or-seeded: deterministic buzz-authenticity scoring.

Input JSON: {"posts": [{"platform","author","date","text","likes","comments","url"}, ...]}
or a bare list of posts. Output: JSON scores, optional HTML report.
Signals describe buzz patterns, never individual accounts.
"""
import argparse, html, json, re, statistics, sys
from collections import Counter
from datetime import date
from itertools import combinations
from pathlib import Path

LEXICON_PATH = Path(__file__).resolve().parents[1] / "lexicons.json"


def load_lexicons(path=None, extra=None):
    """Load the keyword lexicons, optionally overlaying a caller-supplied file.

    The bundled lexicons are category-biased; callers who hit a product category they do
    not cover should extend them rather than edit this module.

    :param path: path to a JSON file with ``promo``/``disclosure``/``negative`` lists,
        replacing the bundled defaults entirely.
    :param extra: same structure, merged into whatever was loaded.
    :returns: dict with ``promo``, ``disclosure`` and ``negative`` string lists.
    """
    data = json.loads(LEXICON_PATH.read_text(encoding="utf-8"))
    lex = {k: list(data.get(k, [])) for k in ("promo", "disclosure", "negative")}
    for source in (path, extra):
        if not source:
            continue
        overlay = json.loads(Path(source).read_text(encoding="utf-8")) if isinstance(source, (str, Path)) else source
        for key in lex:
            for term in overlay.get(key, []):
                if term not in lex[key]:
                    lex[key].append(term)
    return lex


_LEXICONS = None
DISCLOSURE = PROMO = NEGATIVE = None


def _lexicons():
    global _LEXICONS, DISCLOSURE, PROMO, NEGATIVE
    if _LEXICONS is None:
        _LEXICONS = load_lexicons()
        DISCLOSURE, PROMO, NEGATIVE = (_LEXICONS["disclosure"], _LEXICONS["promo"],
                                       _LEXICONS["negative"])
    return _LEXICONS


_lexicons()

def tokens(text):
    text = (text or "").lower()
    words = re.findall(r"[a-z0-9]+", text)
    zh = re.findall(r"[\u4e00-\u9fff]", text)
    return set(words) | set(zh)

def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0

def bucket(value, mid, high):
    return 2 if value >= high else 1 if value >= mid else 0


def platform_has_signal(post):
    """Report whether a post carries engagement data the scorer can compare.

    A post is treated as signal-bearing when it has any like/comment count. Issue-tracker
    and forum rows that report nothing usable do not count toward platform coverage.

    :param post: a post dict.
    :returns: True when the post contributes comparable engagement.
    """
    return bool((post.get("likes") or 0) or (post.get("comments") or 0))

def parse_date(s):
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None

def score(posts, lexicons=None):
    """Score a post sample for signals consistent with coordinated promotion.

    :param posts: list of post dicts with ``platform``/``author``/``date``/``text``/
        ``likes``/``comments``/``url``.
    :param lexicons: optional dict overriding ``promo``/``disclosure``/``negative`` lists.
    :returns: dict with the organic score, band, confidence, per-signal scores and metrics.
    """
    lex = _lexicons() if lexicons is None else lexicons
    promo_terms, disclosure_terms, negative_terms = (lex["promo"], lex["disclosure"],
                                                     lex["negative"])
    n = len(posts)
    if n == 0:
        raise ValueError("no posts")
    toks = [tokens(p.get("text", "")) for p in posts]
    sim_pairs = [(i, j, jaccard(toks[i], toks[j])) for i, j in combinations(range(n), 2)
                 if posts[i].get("author") != posts[j].get("author")]
    dup = sum(1 for _, _, s in sim_pairs if s >= 0.5)
    dup_ratio = dup / max(1, len(sim_pairs))
    cross = sum(1 for i, j, s in sim_pairs if s >= 0.5 and posts[i].get("platform") != posts[j].get("platform"))

    dates = sorted(d for d in (parse_date(p.get("date")) for p in posts) if d)
    burst_ratio = 0.0
    if len(dates) >= 2:
        span = max(1, (dates[-1] - dates[0]).days)
        densest = max(sum(1 for d in dates if 0 <= (d - start).days <= 7) for start in dates)
        burst_ratio = densest / len(dates) if span > 14 else 0.0

    promo = [p for p in posts if any(t in (p.get("text") or "").lower() for t in promo_terms)]
    undisclosed = [p for p in promo if not any(t in (p.get("text") or "").lower() for t in disclosure_terms)]
    disclosure_ratio = len(undisclosed) / len(promo) if promo else 0.0

    authors = Counter(p.get("author") for p in posts)
    concentration = sum(c for _, c in authors.most_common(3)) / n

    ratios = [(p.get("likes") or 0) / max(1, p.get("comments") or 0) for p in posts]
    med = statistics.median(ratios) if ratios else 0
    anomalies = sum(1 for r in ratios if med and r > med * 8) / n

    neg = [p for p in posts if any(t in (p.get("text") or "").lower() for t in negative_terms)]
    neg_likes = sum(p.get("likes") or 0 for p in neg)
    all_likes = sum(p.get("likes") or 0 for p in posts)
    # Weighting by likes fails when the collector reports no engagement: Hacker News
    # comments almost always come back with 0 points, which collapsed this ratio to 0.0
    # regardless of how much criticism the sample held. Fall back to an unweighted share.
    if all_likes >= 5:
        neg_visibility = neg_likes / all_likes
        visibility_basis = "likes"
    else:
        neg_visibility = len(neg) / n
        visibility_basis = "posts"
    # Absence of criticism is unobservable here: a lexicon that matches nothing cannot
    # distinguish "no criticism exists" from "no criticism in my vocabulary". That
    # ambiguity scores 1, not 2. Absence in a sample of 10+ posts, where a healthy
    # conversation would almost certainly surface something, scores 2.
    if neg_visibility >= 0.08:
        neg_score = 0
    elif neg:
        neg_score = 1
    elif n >= 10:
        neg_score = 2
    else:
        neg_score = 1

    signals = {
        "near_duplicate_phrasing": bucket(dup_ratio, 0.02, 0.08),
        "burst_posting": bucket(burst_ratio, 0.4, 0.65),
        "disclosure_absence": bucket(disclosure_ratio, 0.34, 0.67) if promo else 0,
        "creator_concentration": bucket(concentration, 0.4, 0.65),
        "engagement_anomalies": bucket(anomalies, 0.1, 0.25),
        "negative_signal_absence": neg_score,
        "cross_platform_copy": bucket(cross / max(1, dup), 0.25, 0.5) if dup else 0,
    }
    points = sum(signals.values())
    organic = round(100 * (1 - points / 14))
    band = "Likely seeded" if organic < 40 else "Mixed" if organic < 65 else "Mostly organic"
    platforms = sorted({p.get("platform") for p in posts if p.get("platform")})
    # Count only platforms that actually contributed a signal. Adding a second platform
    # that supplies no comparable engagement or signal data (issue trackers alongside
    # comment threads) raises apparent coverage without adding information.
    signal_platforms = {p.get("platform") for p in posts if platform_has_signal(p)}
    confidence = "low" if n < 20 or len(signal_platforms) < 2 else "medium" if n < 50 else "high"
    if n < 10:
        band = "Insufficient data"
    warnings = []
    if not signal_platforms:
        warnings.append(
            "No engagement data in this sample: every post reports zero likes and comments. "
            "Engagement-weighted signals could not run, so the score reflects text patterns only."
        )
    if len(signal_platforms) == 1:
        warnings.append("Single platform with engagement data; cross-platform signals could not run.")
    if any(p.get("date") for p in posts) and not burst_ratio:
        warnings.append("Sample span too short for burst detection.")
    return {"organic_score": organic, "band": band, "confidence": confidence, "seeded_points": points,
            "warnings": warnings,
            "sample_size": n, "platforms": sorted({p.get("platform") for p in posts if p.get("platform")}),
            "signal_platforms": sorted(signal_platforms),
            "signals": signals,
            "metrics": {"duplicate_pair_ratio": round(dup_ratio, 3), "burst_ratio": round(burst_ratio, 3),
                        "undisclosed_promo_ratio": round(disclosure_ratio, 3),
                        "top3_author_share": round(concentration, 3),
                        "negative_visibility": round(neg_visibility, 3),
                        "visibility_basis": visibility_basis}}

SIGNAL_META = {
    "near_duplicate_phrasing": ("Near-duplicate phrasing",
                                "Repeated wording across different authors (EN + ZH)", "duplicate_pair_ratio",
                                "of author pairs"),
    "burst_posting": ("Burst posting", "Share of posts inside the densest 7-day window", "burst_ratio",
                      "of posts"),
    "disclosure_absence": ("Disclosure absence", "Promo posts carrying no #ad / sponsored / 合作 label",
                           "undisclosed_promo_ratio", "of promo posts"),
    "creator_concentration": ("Creator concentration", "Share of posts from the top 3 authors",
                              "top3_author_share", "of posts"),
    "engagement_anomalies": ("Engagement anomalies", "Extreme like:comment ratios vs. the sample median",
                             None, ""),
    "negative_signal_absence": ("Negative-signal absence", "Visible criticism relative to visible praise",
                                "negative_visibility", "of likes"),
    "cross_platform_copy": ("Cross-platform copy", "Same text appearing on more than one platform", None, ""),
}

BAND_TOKENS = {
    "Insufficient data": ("#8b8d98", "#f2f3f5"),
    "Likely seeded": ("#e5484d", "#feeeee"),
    "Mixed": ("#e08a00", "#fff7e8"),
    "Mostly organic": ("#2f9e68", "#ebf8f0"),
}

CHANGE_HINTS = {
    "Likely seeded": ["Disclosed sponsorship (#ad / 合作) on the promo-looking posts",
                      "Independent criticism that draws real engagement",
                      "Posts written in many authors' own words, not shared phrasing",
                      "Evidence from a platform that is missing from this sample"],
    "Mixed": ["Whether the dense window is a launch or festival, not a paid push",
              "Whether criticism is buried here or simply was not collected",
              "Whether third-party affiliate hustle is being read as brand seeding"],
    "Mostly organic": ["A sudden burst of near-identical phrasing",
                       "Promo posts outnumbering critical ones",
                       "Criticism thinning out while praise stays identically worded"],
    "Insufficient data": ["Collect 20+ posts across 2+ platforms",
                          "Add like/comment counts and post dates",
                          "Import a platform export rather than headline summaries"],
}

REPORT_CSS = """
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(900px 520px at 12% -12%,var(--soft),transparent 62%),#f5f6f8;
  color:#101319;font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans SC",sans-serif;
  -webkit-font-smoothing:antialiased;line-height:1.5}
.sheet{max-width:860px;margin:40px auto 64px;background:#fff;border:1px solid #e7e8ec;border-radius:26px;
  overflow:hidden;box-shadow:0 1px 2px rgba(16,19,25,.05),0 30px 70px -30px rgba(16,19,25,.35)}
.hero{position:relative;overflow:hidden;color:#fff;padding:28px 34px 24px;
  background:linear-gradient(140deg,#151920 0%,#1c222b 55%,#111419 100%)}
.hero::before{content:"";position:absolute;top:-260px;right:-180px;width:560px;height:560px;
  background:radial-gradient(circle,var(--accent),transparent 62%);opacity:.34}
.hero>*{position:relative;z-index:1}
.brand{display:flex;align-items:center;gap:10px;font-size:11px;letter-spacing:.18em;
  text-transform:uppercase;color:rgba(255,255,255,.55)}
.brand b{font-size:13px;letter-spacing:.01em;text-transform:none;color:#fff}
.dot{width:8px;height:8px;border-radius:50%;background:var(--accent);
  box-shadow:0 0 0 4px rgba(255,255,255,.08)}
.hero-main{display:flex;gap:32px;align-items:center;justify-content:space-between;flex-wrap:wrap;
  margin-top:20px}
.eyebrow{margin:0 0 8px;font-size:11px;letter-spacing:.16em;text-transform:uppercase;
  color:rgba(255,255,255,.5)}
h1{margin:0;font-size:clamp(24px,4.2vw,37px);line-height:1.12;letter-spacing:-.022em;font-weight:800;
  max-width:23ch;overflow-wrap:anywhere}
.verdict{margin:16px 0 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.pill{background:var(--accent);color:#fff;border-radius:999px;padding:6px 14px;font-size:13px;
  font-weight:700}
.chip{border:1px solid rgba(255,255,255,.22);border-radius:999px;padding:6px 12px;font-size:12px;
  color:rgba(255,255,255,.85)}
.ring{position:relative;width:152px;height:152px;flex:0 0 auto}
.ring svg{display:block;transform:rotate(-90deg)}
.ring-track{stroke:rgba(255,255,255,.13)}
.ring-fill{stroke:var(--accent)}
.ring-center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;
  justify-content:center;gap:3px}
.ring-score{font-size:40px;font-weight:800;line-height:1;letter-spacing:-.03em}
.ring-denom{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:rgba(255,255,255,.55)}
.vitals{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;margin-top:26px;border-radius:14px;
  overflow:hidden;background:rgba(255,255,255,.09)}
.vitals>div{background:rgba(255,255,255,.035);padding:12px 14px}
.vitals dt{margin:0 0 4px;font-size:10px;letter-spacing:.13em;text-transform:uppercase;
  color:rgba(255,255,255,.5)}
.vitals dd{margin:0;font-size:15px;font-weight:650;color:#fff}
.body{padding:30px 34px 6px}
h2{margin:0 0 4px;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:#5d6470}
.sec-note{margin:0 0 14px;font-size:13px;color:#5d6470}
.sigs{list-style:none;margin:0 0 30px;padding:0;border-top:1px solid #e7e8ec}
.sig{display:grid;grid-template-columns:minmax(0,1fr) 128px 54px;gap:16px;align-items:center;
  padding:13px 0;border-bottom:1px solid #e7e8ec}
.sig-text{min-width:0}
.sig-label{display:block;font-size:14.5px;font-weight:650}
.sig-note{display:block;margin-top:2px;font-size:12.5px;color:#5d6470;overflow-wrap:anywhere}
.hint{display:inline-block;margin-top:6px;padding:2px 8px;border-radius:999px;background:#f2f3f6;
  font-size:11px;color:#3c4250;font-variant-numeric:tabular-nums}
.sig-meter{height:8px;border-radius:999px;background:#eceef2;overflow:hidden}
.sig-meter i{display:block;height:100%;border-radius:999px}
.sig-value{font-size:13.5px;font-weight:700;text-align:right;font-variant-numeric:tabular-nums}
i.l0{background:linear-gradient(90deg,#4cc38a,#2f9e68)}
i.l1{background:linear-gradient(90deg,#f7c948,#e08a00)}
i.l2{background:linear-gradient(90deg,#ff7b72,#d13b40)}
.lv0{color:#2f9e68}.lv1{color:#c47a00}.lv2{color:#d13b40}
.ruler{position:relative;height:9px;border-radius:999px;margin:34px 0 8px;
  background:linear-gradient(90deg,#e5484d 0 40%,#e08a00 40% 65%,#2f9e68 65% 100%)}
.ruler mark{position:absolute;top:-8px;width:5px;height:25px;border-radius:3px;background:#fff;
  border:2px solid #101319;transform:translateX(-50%)}
.ruler-scale{display:flex;justify-content:space-between;font-size:10.5px;color:#8b8d98;
  letter-spacing:.08em;margin-bottom:30px}
.warn{margin:0 0 20px;padding:11px 14px;border:1px solid #efd9a4;border-radius:12px;background:#fff9ea;
  font-size:13px;color:#6b4b00}
.evidence{display:grid;grid-template-columns:repeat(auto-fit,minmax(238px,1fr));gap:12px;
  list-style:none;margin:0 0 28px;padding:0}
.ev{border:1px solid #e7e8ec;border-radius:14px;padding:14px;background:#fcfcfd}
.ev-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.tag{padding:2px 7px;border-radius:6px;background:#101319;color:#fff;font-size:10px;
  letter-spacing:.1em;text-transform:uppercase;font-weight:650}
.ev-meta{font-size:11.5px;color:#5d6470}
.ev-reason{display:inline-block;margin-top:8px;font-size:11.5px;font-weight:700;color:var(--accent)}
.ev-text{margin:8px 0 10px;font-size:13.5px;color:#222733;overflow-wrap:anywhere}
.ev-link{font-size:12px;font-weight:600;color:#1f5eff;text-decoration:none}
.ev-link:hover{text-decoration:underline}
.change{list-style:none;margin:0 0 28px;padding:0}
.change li{position:relative;margin-bottom:7px;padding-left:20px;font-size:13.5px;color:#2c313c}
.change li::before{content:"";position:absolute;left:4px;top:7px;width:7px;height:7px;
  border-radius:2px;background:var(--accent);transform:rotate(45deg)}
footer{border-top:1px solid #e7e8ec;background:#fafafb;padding:16px 34px 22px;font-size:12px;
  color:#5d6470}
footer b{color:#101319}
@media (max-width:620px){
  .sheet{margin:16px 10px 40px;border-radius:20px}
  .hero,.body{padding-left:22px;padding-right:22px}
  .vitals{grid-template-columns:repeat(2,1fr)}
  .sig{grid-template-columns:minmax(0,1fr) 54px;row-gap:10px}
  .sig-meter{grid-column:1/-1;grid-row:2}
  footer{padding-left:22px;padding-right:22px}
}
@media print{
  body{background:#fff}
  .sheet{margin:0;border:0;border-radius:0;box-shadow:none}
  .hero{-webkit-print-color-adjust:exact;print-color-adjust:exact}
}
"""


def _esc(value):
    return html.escape(str(value)) if value is not None else ""


def _signals_html(result):
    metrics = result.get("metrics", {})
    rows = []
    for key, value in result["signals"].items():
        label, note, metric_key, unit = SIGNAL_META.get(
            key, (key.replace("_", " ").title(), "", None, ""))
        level = int(round(value))
        width = max(3.0, value / 2 * 100)
        hint = ""
        if metric_key and metric_key in metrics:
            hint = f'<span class="hint">{metrics[metric_key] * 100:.0f}% {unit}</span>'
        shown = int(value) if float(value).is_integer() else value
        readout = "organic-looking" if level == 0 else "ambiguous" if level == 1 else "seeded-looking"
        rows.append(
            f'<li class="sig"><div class="sig-text"><span class="sig-label">{_esc(label)}</span>'
            f'<span class="sig-note">{_esc(note)}</span>{hint}</div>'
            f'<div class="sig-meter" aria-label="{shown} of 2, {readout}">'
            f'<i class="l{level}" style="width:{width:.0f}%"></i></div>'
            f'<span class="sig-value lv{level}">{shown}/2</span></li>')
    return "".join(rows)


def _phrase_hits(low, words):
    return any(w in low for w in words)


def _evidence_html(posts, lexicons=None):
    if not posts:
        return ""
    lex = _lexicons() if lexicons is None else lexicons
    promo_terms, disclosure_terms, negative_terms = (lex["promo"], lex["disclosure"],
                                                     lex["negative"])
    promo, critical, other = [], [], []
    for post in posts:
        low = (post.get("text") or "").lower()
        if _phrase_hits(low, promo_terms) and not _phrase_hits(low, disclosure_terms):
            promo.append(post)
        elif _phrase_hits(low, negative_terms):
            critical.append(post)
        else:
            other.append(post)
    by_likes = lambda p: (-(p.get("likes") or 0), str(p.get("author")))
    picks = ([("Promo language, no disclosure", p) for p in sorted(promo, key=by_likes)[:3]]
             + [("Specific criticism", p) for p in sorted(critical, key=by_likes)[:2]])
    if len(picks) < 3:
        picked = {id(p) for _, p in picks}
        for post in sorted(other, key=by_likes):
            if len(picks) >= 3:
                break
            if id(post) not in picked:
                picks.append(("High-visibility post", post))
    cards = []
    for reason, post in picks[:5]:
        text = re.sub(r"\s+", " ", post.get("text") or "").strip()
        if len(text) > 240:
            text = text[:237].rstrip() + "…"
        url = post.get("url") or ""
        link = (f'<a class="ev-link" href="{_esc(url)}" rel="noopener noreferrer">View source →</a>'
                if url.startswith("http") else "")
        likes, comments = post.get("likes"), post.get("comments")
        meta = " · ".join(part for part in (
            _esc(post.get("author")) if post.get("author") else "",
            _esc(post.get("date")) if post.get("date") else "",
            f"{likes} likes" if likes is not None else "",
            f"{comments} comments" if comments is not None else "") if part)
        cards.append(
            f'<li class="ev"><div class="ev-top"><span class="tag">{_esc(post.get("platform") or "post")}</span>'
            f'<span class="ev-meta">{meta}</span></div>'
            f'<span class="ev-reason">{_esc(reason)}</span>'
            f'<p class="ev-text">{_esc(text)}</p>{link}</li>')
    note = ("Promo-pattern posts and criticism side by side — reach is not consensus."
            if promo and critical else "Representative posts from the sample.")
    return (f'<h2>Evidence sample</h2><p class="sec-note">{note}</p>'
            f'<ul class="evidence">{"".join(cards)}</ul>')


def _platforms_html(platforms):
    if not platforms:
        return "—"
    shown = ", ".join(platforms[:3])
    return shown + (f" +{len(platforms) - 3} more" if len(platforms) > 3 else "")


def render_html(topic, result, posts=None, lexicons=None):
    accent, soft = BAND_TOKENS.get(result["band"], BAND_TOKENS["Mixed"])
    score = result["organic_score"]
    circumference = 414.69  # 2 * pi * 66
    dash = circumference * score / 100
    band = result["band"]
    warns = list(result.get("warnings") or [])
    if band == "Insufficient data":
        warns.insert(0, "Fewer than 10 posts — no verdict is issued. "
                        "The number below is provisional and shown only for calibration.")
    warnings = "".join(f'<p class="warn">{_esc(w)}</p>' for w in warns)
    change = "".join(f"<li>{_esc(item)}</li>" for item in CHANGE_HINTS.get(band, []))
    evidence = _evidence_html(posts, lexicons)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>real-or-seeded — {_esc(topic)}</title>
<style>:root{{--accent:{accent};--soft:{soft}}}{REPORT_CSS}</style></head>
<body><main class="sheet">
<header class="hero"><div class="brand"><span class="dot"></span><b>real-or-seeded</b><span>sample report</span></div>
<div class="hero-main"><div>
<p class="eyebrow">Is this hype real, or was it seeded?</p>
<h1>{_esc(topic)}</h1>
<div class="verdict"><span class="pill">{_esc(band)}</span>
<span class="chip">confidence: {_esc(result["confidence"])}</span>
<span class="chip">{result["sample_size"]} posts</span></div></div>
<div class="ring"><svg viewBox="0 0 160 160" width="152" height="152" role="img" aria-label="Organic score {score} of 100">
<circle class="ring-track" cx="80" cy="80" r="66" fill="none" stroke-width="13"/>
<circle class="ring-fill" cx="80" cy="80" r="66" fill="none" stroke-width="13" stroke-linecap="round"
 stroke-dasharray="{dash:.1f} {circumference:.1f}"/></svg>
<div class="ring-center"><span class="ring-score">{score}</span><span class="ring-denom">/ 100 organic</span></div></div></div>
<dl class="vitals">
<div><dt>Sample</dt><dd>{result["sample_size"]} posts</dd></div>
<div><dt>Platforms</dt><dd>{_esc(_platforms_html(result["platforms"]))}</dd></div>
<div><dt>Confidence</dt><dd>{_esc(result["confidence"])}</dd></div>
<div><dt>Seeded points</dt><dd>{result["seeded_points"]} / 14</dd></div>
</dl></header>
<section class="body">
{warnings}
<h2>Signal breakdown</h2><p class="sec-note">0 = organic-looking · 2 = seeded-looking. Points sum to {result["seeded_points"]} of 14.</p>
<ul class="sigs">{_signals_html(result)}</ul>
<div class="ruler" aria-hidden="true"><mark style="left:{score}%"></mark></div>
<div class="ruler-scale"><span>0</span><span>40 seeded</span><span>65 organic</span><span>100</span></div>
{evidence}
<h2>What would change this read</h2><ul class="change">{change}</ul>
</section>
<footer><b>Signals consistent with coordinated promotion — not proof that any account is fake.</b>
Disclosure that cannot be checked is unknown, not absent. The score describes this collected sample
({result["sample_size"]} posts), not the whole conversation about the topic.</footer>
</main></body></html>"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--topic", default="Topic")
    ap.add_argument("--html", dest="html_path")
    ap.add_argument("--lexicons", metavar="FILE",
                    help="JSON file with promo/disclosure/negative terms merged over the bundled lexicons")
    args = ap.parse_args()
    data = json.load(open(args.input, encoding="utf-8"))
    posts = data["posts"] if isinstance(data, dict) else data
    lexicons = load_lexicons(extra=args.lexicons) if args.lexicons else load_lexicons()
    result = score(posts, lexicons=lexicons)
    result["lexicons"] = {k: len(v) for k, v in lexicons.items()}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.html_path:
        open(args.html_path, "w", encoding="utf-8").write(
            render_html(args.topic, result, posts, lexicons=lexicons))

if __name__ == "__main__":
    main()
