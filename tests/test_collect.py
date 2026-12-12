import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "real-or-seeded", "scripts"))
from collect import parse_hn, parse_github, normalise, relevant

HN = {"hits": [
    {"objectID": "1", "author": "alice", "created_at": "2026-12-01T10:00:00Z",
     "title": "Show HN: Example Serum", "story_text": "We launched today.",
     "points": 42, "num_comments": 17, "url": "https://example.com"},
    {"objectID": "2", "author": "bob", "created_at": "2026-12-02T10:00:00Z",
     "comment_text": "Tried it, broke my skin.", "points": None, "num_comments": None},
    {"objectID": "3", "author": "nobody", "created_at": "2026-12-03T10:00:00Z"},
]}

GH = {"items": [
    {"title": "Example Serum integration", "body": "Please add support.",
     "user": {"login": "carol"}, "created_at": "2026-12-01T09:00:00Z",
     "reactions": {"total_count": 5}, "comments": 3,
     "html_url": "https://github.com/x/y/issues/1"},
    {"title": "", "body": "", "user": {"login": "dan"},
     "created_at": "2026-12-02T09:00:00Z", "comments": 0, "html_url": "https://github.com/x/y/issues/2"},
]}

class TestCollectors(unittest.TestCase):
    def test_hn_parse(self):
        posts = parse_hn(HN)
        self.assertEqual(len(posts), 2)  # empty hit dropped
        self.assertEqual(posts[0]["platform"], "hackernews")
        self.assertEqual(posts[0]["likes"], 42)
        self.assertEqual(posts[0]["date"], "2026-12-01")
        self.assertIn("Show HN", posts[0]["text"])
        self.assertEqual(posts[1]["url"], "https://news.ycombinator.com/item?id=2")
        self.assertEqual(posts[1]["likes"], 0)

    def test_github_parse(self):
        posts = parse_github(GH)
        self.assertEqual(len(posts), 1)  # empty item dropped
        self.assertEqual(posts[0]["author"], "carol")
        self.assertEqual(posts[0]["likes"], 5)
        self.assertEqual(posts[0]["comments"], 3)

    def test_normalise_coerces_numbers(self):
        posts = normalise([{"text": "hi", "likes": "12", "comments": "x"}])
        self.assertEqual(posts[0]["likes"], 12)
        self.assertEqual(posts[0]["comments"], 0)

    def test_relevant_requires_all_latin_terms(self):
        # Regression: OR-matching made "West Country cider" keep every "country" thread.
        posts = [{"text": "a West Country cider orchard"}, 
                 {"text": "this country is going to the dogs"},
                 {"text": "cider only, no geography"}]
        kept = relevant(posts, "West Country cider")
        self.assertEqual(len(kept), 1)
        self.assertIn("orchard", kept[0]["text"])

    def test_relevant_keeps_short_terms_like_ai(self):
        # Regression: terms of 2 chars were dropped, so "Devin AI" filtered on "Devin"
        # alone and admitted unrelated projects.
        posts = [{"text": "Devin AI shipped a feature"},
                 {"text": "Devin the person's personal blog"}]
        kept = relevant(posts, "Devin AI")
        self.assertEqual(len(kept), 1)
        self.assertIn("feature", kept[0]["text"])

    def test_relevant_matches_cjk_substring(self):
        posts = [{"text": "爆旋陀螺熱潮好誇張"}, {"text": "完全無關的內容"}]
        kept = relevant(posts, "爆旋陀螺")
        self.assertEqual(len(kept), 1)

    def test_relevant_does_not_match_inside_words(self):
        # Regression: "Creami" matched inside "screaming", filling the sample with
        # unrelated Anthropic and civil-service threads.
        posts = [{"text": "the firmware screams when it stops"},
                 {"text": "screaming about the Daily Mail again"},
                 {"text": "I want to return our Ninja Creami Deluxe"}]
        kept = relevant(posts, "Ninja CREAMi")
        self.assertEqual(len(kept), 1)
        self.assertIn("Deluxe", kept[0]["text"])

    def test_relevant_single_term_respects_boundaries(self):
        posts = [{"text": "everyone is screaming"}, {"text": "the Creami is great"}]
        kept = relevant(posts, "Creami")
        self.assertEqual(len(kept), 1)
        self.assertIn("great", kept[0]["text"])

if __name__ == "__main__":
    unittest.main()
