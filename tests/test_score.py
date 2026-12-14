import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/real-or-seeded/scripts"))
from score import score, render_html

ROOT = pathlib.Path(__file__).parents[1]

class TestScore(unittest.TestCase):
    def test_sample_posts_seeded_leaning(self):
        posts = json.loads((ROOT / "examples/sample-posts.json").read_text())["posts"]
        r = score(posts)
        self.assertLess(r["organic_score"], 65)
        self.assertEqual(r["sample_size"], 12)

    def test_organic_control_scores_high(self):
        posts = [{"platform": "reddit", "author": f"u{i}", "date": f"2026-{1 + i % 10:02d}-15",
                  "text": f"my workflow note {i} sync pricing complaint mobile tables learning curve {i}",
                  "likes": 100 + i, "comments": 40, "url": ""} for i in range(20)]
        posts[0]["text"] += " disappointed waste"
        r = score(posts)
        self.assertGreaterEqual(r["organic_score"], 65)

    def test_validation_samples_discriminate(self):
        samples = json.loads((ROOT / "examples/validation-samples.json").read_text())["samples"]
        scores = {s["topic"]: s["organic_score"] for s in samples}
        self.assertLess(scores["Florasis 花西子 并蒂同心 Qixi limited edition"], scores["Obsidian (organic control)"])

    def test_report_escapes_markup_and_flags_thin_samples(self):
        posts = [{"platform": "reddit", "author": "a", "text": "shop now <script>alert(1)</script>",
                  "likes": 3, "url": "https://example.com/x"}]
        doc = render_html("Topic <b>", score(posts), posts)
        self.assertNotIn("<script>alert(1)</script>", doc)
        self.assertIn("Topic &lt;b&gt;", doc)
        self.assertIn("Insufficient data", doc)
        self.assertIn("https://example.com/x", doc)

    def test_negative_absence_is_dataset_scoped_not_lexicon_scoped(self):
        # A lexicon matching nothing cannot distinguish "no criticism exists" from
        # "no criticism in my vocabulary". The cap depends on sample size, not on
        # whether a term happened to fire.
        posts = [{"platform": "reddit", "author": f"u{i}", "date": f"2026-01-{i+1:02d}",
                  "text": f"neutral note number {i} about a product", "likes": 10,
                  "comments": 5, "url": ""} for i in range(12)]
        r = score(posts, lexicons={"promo": [], "disclosure": [], "negative": ["zzzznope"]})
        self.assertEqual(r["signals"]["negative_signal_absence"], 2)

    def test_thin_sample_does_not_claim_max_negative_absence(self):
        posts = [{"platform": "reddit", "author": f"u{i}", "date": f"2026-01-{i+1:02d}",
                  "text": f"neutral note {i}", "likes": 1, "comments": 0, "url": ""}
                 for i in range(4)]
        r = score(posts, lexicons={"promo": [], "disclosure": [], "negative": ["zzzznope"]})
        self.assertEqual(r["signals"]["negative_signal_absence"], 1)

    def test_custom_negative_lexicon_lifts_criticism(self):
        posts = [{"platform": "x", "author": f"u{i}", "date": f"2026-01-{i+1:02d}",
                  "text": f"scalper priced queue note {i}", "likes": 10, "comments": 1,
                  "url": ""} for i in range(12)]
        r = score(posts, lexicons={"promo": [], "disclosure": [], "negative": ["scalper"]})
        self.assertEqual(r["signals"]["negative_signal_absence"], 0)

    def test_bundled_lexicons_cover_collector_market_criticism(self):
        # Regression: a skincare-only lexicon missed every scalping/queue complaint.
        from score import load_lexicons
        lex = load_lexicons()
        for term in ("炒價", "黃牛", "缺貨", "排隊", "scalper", "overhyped", "astroturf"):
            self.assertIn(term, lex["negative"])

    def test_beyblade_case_study_scores_mostly_organic(self):
        posts = json.loads((ROOT / "examples/beyblade-x-posts.json").read_text())["posts"]
        r = score(posts)
        self.assertEqual(r["sample_size"], 55)
        self.assertGreaterEqual(r["organic_score"], 65)
        self.assertEqual(r["signals"]["negative_signal_absence"], 0)

    def test_ninja_creami_case_study_scores_mostly_organic(self):
        # Published number in examples/ninja-creami-case-study.md: 79, low confidence.
        posts = json.loads((ROOT / "examples/ninja-creami-reddit-posts.json").read_text())["posts"]
        r = score(posts)
        self.assertEqual(r["sample_size"], 36)
        self.assertEqual(r["organic_score"], 79)
        self.assertEqual(r["confidence"], "low")

    def test_negative_visibility_falls_back_when_no_engagement_reported(self):
        # Regression: HN comments come back with 0 points, so a likes-weighted ratio
        # collapsed to 0.0 and criticism was scored as absent on a 22% critical sample.
        posts = [{"platform": "hackernews", "author": f"u{i}", "date": f"2026-01-{i+1:02d}",
                  "text": ("this is a scam and a waste" if i < 5 else f"neutral note {i}"),
                  "likes": 0, "comments": 0, "url": ""} for i in range(20)]
        r = score(posts, lexicons={"promo": [], "disclosure": [], "negative": ["scam"]})
        self.assertEqual(r["metrics"]["visibility_basis"], "posts")
        self.assertEqual(r["signals"]["negative_signal_absence"], 0)
        self.assertAlmostEqual(r["metrics"]["negative_visibility"], 0.25, places=3)

    def test_likes_weighting_still_used_when_engagement_exists(self):
        posts = [{"platform": "x", "author": f"u{i}", "date": f"2026-01-{i+1:02d}",
                  "text": "scam" if i == 0 else "fine", "likes": 100 if i == 0 else 1,
                  "comments": 1, "url": ""} for i in range(12)]
        r = score(posts, lexicons={"promo": [], "disclosure": [], "negative": ["scam"]})
        self.assertEqual(r["metrics"]["visibility_basis"], "likes")

    def test_confidence_ignores_platforms_without_signal(self):
        # Regression: adding a GitHub issue tracker with no engagement raised confidence
        # from low to medium despite contributing zero signal.
        hn = [{"platform": "hackernews", "author": f"u{i}", "date": f"2026-01-{i+1:02d}",
               "text": f"note {i}", "likes": 0, "comments": 0, "url": ""} for i in range(12)]
        gh = [{"platform": "github", "author": f"g{i}", "date": f"2026-01-{i+1:02d}",
               "text": f"issue {i}", "likes": 0, "comments": 0, "url": ""} for i in range(12)]
        r = score(hn + gh, lexicons={"promo": [], "disclosure": [], "negative": ["zzz"]})
        self.assertEqual(len(r["platforms"]), 2)
        self.assertEqual(r["signal_platforms"], [])
        self.assertEqual(r["confidence"], "low")

if __name__ == "__main__":
    unittest.main()
