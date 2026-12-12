#!/usr/bin/env python3
"""Tiered data collection helpers. No API key required to start.

Built-in no-key collectors (v0.1 scope):
  --hn QUERY        Hacker News stories+comments via the public Algolia API
  --github QUERY    GitHub issues/discussions search (unauthenticated;
                    optional GITHUB_TOKEN raises the rate limit)

Other tiers:
  --diagnose        report which tiers this machine can use
  --import FILE     normalise a JSON/CSV export into posts.json for score.py

Agent web search (Tier 1) and platform APIs/sessions (Tiers 3-5) are
documented in docs/data-access.md; they are not bundled collectors.
"""
import argparse, csv, json, os, shutil, sys, urllib.parse, urllib.request

FIELDS = ["platform", "author", "date", "text", "likes", "comments", "url"]
UA = {"User-Agent": "real-or-seeded/0.1 (+https://github.com/real-or-seeded)"}

def normalise(rows):
    posts = []
    for r in rows:
        if not (r.get("text") or "").strip():
            continue
        post = {f: r.get(f, "") for f in FIELDS}
        for f in ("likes", "comments"):
            try:
                post[f] = int(float(post[f])) if str(post[f]).strip() else 0
            except ValueError:
                post[f] = 0
        posts.append(post)
    return posts

def load(path):
    if path.endswith(".csv"):
        with open(path, newline="", encoding="utf-8") as fh:
            return normalise(list(csv.DictReader(fh)))
    data = json.load(open(path, encoding="utf-8"))
    return normalise(data["posts"] if isinstance(data, dict) else data)

def _get_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)

# --- Hacker News (Algolia public API, no key) ---

def parse_hn(payload):
    rows = []
    for hit in payload.get("hits", []):
        text = hit.get("title") or hit.get("comment_text") or hit.get("story_text") or ""
        if hit.get("title") and hit.get("story_text"):
            text = hit["title"] + ". " + hit["story_text"]
        rows.append({
            "platform": "hackernews",
            "author": hit.get("author", ""),
            "date": (hit.get("created_at") or "")[:10],
            "text": text,
            "likes": hit.get("points") or 0,
            "comments": hit.get("num_comments") or 0,
            "url": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID','')}",
        })
    return normalise(rows)

def collect_hn(query, limit=50):
    q = urllib.parse.urlencode({"query": query, "tags": "(story,comment)", "hitsPerPage": limit})
    return parse_hn(_get_json(f"https://hn.algolia.com/api/v1/search_by_date?{q}"))

# --- GitHub search (unauthenticated; GITHUB_TOKEN optional) ---

def parse_github(payload):
    rows = []
    for item in payload.get("items", []):
        if ((item.get("user") or {}).get("login", "")).endswith("[bot]"):
            continue
        body = (item.get("body") or "").strip()
        text = item.get("title", "") + (". " + body[:500] if body else "")
        rows.append({
            "platform": "github",
            "author": (item.get("user") or {}).get("login", ""),
            "date": (item.get("created_at") or "")[:10],
            "text": text,
            "likes": (item.get("reactions") or {}).get("total_count", 0),
            "comments": item.get("comments", 0),
            "url": item.get("html_url", ""),
        })
    return normalise(rows)

def collect_github(query, limit=50):
    q = urllib.parse.urlencode({"q": query, "sort": "created", "order": "desc",
                                  "per_page": min(limit, 100)})
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return parse_github(_get_json(f"https://api.github.com/search/issues?{q}", headers))

def diagnose():
    tiers = [
        ("Tier 0 demo/import", True, "fixtures and JSON/CSV import always work"),
        ("Tier 1 Hacker News + GitHub", True, "built-in collectors, no key (GitHub unauthenticated search is rate-limited; GITHUB_TOKEN optional)"),
        ("Tier 1 agent web search", True, "provided by the host agent, no key; lower fidelity"),
        ("Tier 2 yt-dlp (YouTube)", bool(shutil.which("yt-dlp")), "install yt-dlp; unofficial, may be IP-blocked"),
        ("Tier 3 YouTube Data API", bool(os.environ.get("YOUTUBE_API_KEY")), "set YOUTUBE_API_KEY (free quota); not a bundled collector in v0.1"),
        ("Tier 3 Reddit OAuth", bool(os.environ.get("REDDIT_CLIENT_ID")), "set REDDIT_CLIENT_ID/SECRET (approval required); not bundled in v0.1"),
        ("Tier 4 Xiaohongshu MCP", bool(os.environ.get("XIAOHONGSHU_MCP_URL")), "run a logged-in xiaohongshu-mcp locally; not bundled in v0.1"),
        ("Tier 5 hosted data API", bool(os.environ.get("SCRAPECREATORS_API_KEY") or os.environ.get("TIKHUB_API_KEY")), "set SCRAPECREATORS_API_KEY or TIKHUB_API_KEY; not bundled in v0.1"),
    ]
    for name, ok, hint in tiers:
        print(f"{'OK ' if ok else '-- '} {name}: {hint}")
    return tiers

def relevant(posts, query):
    """Keep posts that actually match every significant term of the query.

    Multi-term queries require all terms (AND), not any (OR): an OR filter on
    "West Country cider" keeps every thread that mentions "country" or "west", which
    buries the real matches. Short latin terms such as "ai" are kept rather than
    dropped, since dropping them silently narrows e.g. "Devin AI" to "Devin" and
    admits unrelated projects.

    :param posts: parsed post dicts.
    :param query: the search query the posts were collected for.
    :returns: the subset of ``posts`` matching the query.
    """
    import re
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 1]
    cjk = "".join(re.findall(r"[\u4e00-\u9fff]", query))
    # Latin terms need word boundaries: plain substring matching let "Creami" match
    # inside "screaming" and "Creami" inside "screaming", filling the sample with
    # unrelated threads. CJK has no word boundaries, so substring is correct there.
    patterns = [re.compile(rf"\b{re.escape(w)}\b") for w in words]
    def hit(text):
        t = (text or "").lower()
        if cjk:
            return cjk in t
        return bool(patterns) and all(p.search(t) for p in patterns)
    return [p for p in posts if hit(p.get("text"))]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--import", dest="import_path")
    ap.add_argument("--hn", metavar="QUERY")
    ap.add_argument("--github", metavar="QUERY")
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--out", default="posts.json")
    args = ap.parse_args()
    if args.diagnose:
        diagnose(); return
    posts = []
    if args.import_path:
        posts += load(args.import_path)
    if args.hn:
        posts += relevant(collect_hn(args.hn, args.limit), args.hn)
    if args.github:
        posts += relevant(collect_github(args.github, args.limit), args.github)
    if not (args.import_path or args.hn or args.github):
        ap.print_help(); sys.exit(2)
    json.dump({"posts": posts}, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"wrote {len(posts)} posts to {args.out}")

if __name__ == "__main__":
    main()
