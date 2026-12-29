"""What the site answers by itself, the hidden-name headline, question pairs, the cart and the software line in the report."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from test_agentic_seo import SCRIPT, seo
from test_buy_and_access import WORDS, site

import site_only

TOOL = os.path.join(os.path.dirname(SCRIPT), "site_only.py")


class SiteOnly(unittest.TestCase):
    def check(self, answers, robots=""):
        srv, url = site({"/robots.txt": robots, "/ship": f"<h1>Shipping</h1><p>It\u2019s <b>$6</b> in the US, and free over $75.</p>{WORDS}",
                         "/policies/refund-policy": f"<p>You have 30 days to return it.</p>{WORDS}",
                         "/app": "<div id=app></div><script>x='Pause any time for up to 3 months'</script>"})
        try:
            rows = [{"question": "Q", **a, **({"url": url + a["url"]} if a.get("url") else {})} for a in answers]
            return site_only.check({"answers": rows}, pause=0)["answers"]
        finally:
            srv.shutdown()
            srv.server_close()

    def test_a_quote_counts_only_when_the_page_says_it(self):
        got = self.check([{"quote": "It's $6 in the US, and free over $75.", "url": "/ship"}, {"quote": "Shipping is free worldwide.", "url": "/ship"},
                          {"quote": "MISSING"}, {"quote": None}, {"quote": "Free.", "url": ""}, {"quote": "It's here", "url": "/gone"}])
        self.assertEqual([r["status"] for r in got], ["yes", "wrong", "missing", "missing", "wrong", "unread"])
        self.assertEqual(got[1]["quote"], "")  # a sentence the page doesn't have is never shown as theirs

    def test_an_answer_only_a_browser_sees(self):
        self.assertEqual(self.check([{"quote": "Pause any time for up to 3 months", "url": "/app"}])[0]["status"], "script")

    def test_an_answer_ai_may_not_read(self):
        ask = [{"quote": "You have 30 days to return it.", "url": "/policies/refund-policy"}]
        self.assertEqual(self.check(ask, "User-agent: *\nDisallow: /policies/")[0]["status"], "blocked")
        self.assertEqual(self.check(ask, "User-agent: PerplexityBot\nDisallow: /policies/")[0]["note"], "The answer is there, but your robots.txt keeps PerplexityBot off that page.")
        self.assertEqual(self.check(ask)[0]["status"], "yes")

    def test_the_name_is_hidden(self):
        srv, url = site({"/": "<meta property='og:site_name' content='Northbeam'><title>x</title><nav>Shop now for the best lamps</nav><h1>Northbeam lights <span>your calls</span></h1>"
                              "<p>The Arc Lamp makes you look good on video.</p><a>Buy</a><p>For people who work from home.</p><p>And one more line of text.</p>"})
        try:
            text = site_only.headline(url, ["Arc Lamp"])
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(text, "[name] lights your calls\nThe [name] makes you look good on video.\nFor people who work from home.")

    def test_every_set_prints_a_prompt(self):
        for name, (_, asks) in site_only.SETS.items():
            out = subprocess.run([sys.executable, TOOL, "questions", name, "--site", "https://x.com"], capture_output=True, text=True, check=True).stdout
            self.assertIn(f"{len(asks)}. {asks[-1]}", out)
            self.assertIn("Write MISSING", out)


class InTheReport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.put("audit.json", {"site": "x.com", "date": "2026-12-28", "points": {"6": {"status": "pass", "evidence": ["Fine."]}}})
        self.put("questions.json", {"brand": "Northbeam", "questions": ["Best lamp?"], "pairs": [{"changed": "2 lamps, then 2,000", "a": "Lamp for 2 people?", "b": "Lamps for 2,000 people?"}]})

    def put(self, name, data):
        seo.write(os.path.join(self.dir, name), data if isinstance(data, str) else json.dumps(data))

    def pair(self, side, *picks):
        for i, p in enumerate(picks, 1):
            self.put(f"answers/2026-12-28/claude/p1{side}-{i}.md", f"picks: {p}\n\nGet the {p}.")

    def report(self):
        r = subprocess.run([sys.executable, SCRIPT, "report", "--out", self.dir], capture_output=True, text=True, check=True)
        pages = []
        for n in ("report.md", "report.html"):
            with open(os.path.join(self.dir, n), encoding="utf-8") as f:
                pages.append(f.read())
        return r.stdout, r.stderr, *pages

    def test_a_pair_shows_who_drops_out_and_never_touches_the_score(self):
        self.pair("a", "Northbeam", "Northbeam", "BenQ")
        self.pair("b", "BenQ", "BenQ", "BenQ")
        out, err, md, page = self.report()
        for text in (out, md, page):
            self.assertIn("You drop out.", text)
            self.assertIn("2 lamps, then 2,000", text)
            self.assertIn("BenQ comes in: 1 of 3, then 3 of 3.", " ".join(text.split()))
        self.assertNotIn("named you in", out)
        self.assertEqual(err, "")
        said = subprocess.run([sys.executable, SCRIPT, "answers", "--out", self.dir], capture_output=True, text=True, check=True).stdout
        self.assertIn("You drop out.", said)

    def test_a_small_move_or_a_single_run_says_nothing(self):
        self.pair("a", "Northbeam", "Northbeam", "BenQ")
        self.pair("b", "Northbeam", "BenQ", "BenQ")
        self.assertEqual(seo.read_pairs(self.dir)[0][0]["said"], "About the same for you.")
        os.remove(os.path.join(self.dir, "answers/2026-12-28/claude/p1b-3.md"))
        self.assertIn("Too few", seo.read_pairs(self.dir)[0][0]["said"])

    def test_a_cart_that_lies_fails_step_6(self):
        self.put("findings.json", {"cart": {"pressed": "Arc Lamp, $129", "said": "Added", "in_cart": "0 items", "ok": False}})
        out, _, md, _ = self.report()
        self.assertIn("YOUR CART STAYED EMPTY", out)
        self.assertEqual(seo.cart_title({"in_cart": "1 Arc Lamp", "ok": False}), "Your cart doesn't show the price")
        self.assertEqual(seo.cart_title({"in_cart": "1 Arc Lamp, $139.00", "ok": False}), "Your cart doesn't match the page")
        self.assertRegex(out, r"6  Let agents check out as a guest\s+FIX")
        self.assertIn('The page said "Added". In the cart: 0 items.', md)

    def test_site_answers_headline_and_software_are_shown(self):
        self.put("site-checked.json", {"answers": [{"set": "After the sale", "question": "What does shipping cost?", "status": "missing", "quote": "", "note": ""},
                                                   {"set": "After the sale", "question": "Days to return?", "status": "yes", "quote": "<b>30 days</b>", "note": ""}],
                                       "headline": {"text": "Light, solved", "runs": [{"right": ["sells"]}, {"right": []}, {"right": ["sells"]}], "better": "Desk lamps for video calls, $129", "better_runs": [{"right": ["sells", "for", "costs"]}] * 3}})
        self.put("software/summary.json", {"line": "An agent has 2 reasons to leave you.", "reasons": ["It can't log in"]})
        out, err, md, page = self.report()
        self.assertIn("ASKED FROM YOUR SITE ONLY: AFTER THE SALE\n1 of 2 answered", out)
        self.assertRegex(out, r"What you sell\s+2 of 3\s+3 of 3")
        self.assertIn("An agent has 2 reasons to leave you.", out)
        self.assertIn("[All of it](software/report.md)", md)
        self.assertNotIn("<b>30 days</b>", page)
        self.assertEqual(err, "")

    def test_an_untested_headline_and_a_blocked_answer_are_explained(self):
        self.put("site-checked.json", {"read_by": "the agent that ran this", "answers": [{"set": "S", "question": "Q?", "status": "blocked", "quote": "30 days", "note": "robots.txt keeps AI off."}],
                                       "headline": {"text": "Made for more", "runs": [], "better": "Trail shoes, $98"}})
        out, _, md, page = self.report()
        for text in (out, md, page):
            self.assertIn("Not tested yet", text)
            self.assertIn("Trail shoes, $98", text)
            self.assertIn("Read by the agent that ran this.", " ".join(text.split()))
            self.assertIn("0 of 1 answered, 1 more on a page AI can't read", " ".join(text.split()).replace("&#x27;", "'"))
        self.assertIn("robots.txt keeps AI off.", out)

    def test_broken_files_are_said_and_left_out(self):
        self.put("site-checked.json", "{oops")
        self.assertIn("site-checked.json is not valid", self.report()[1])


if __name__ == "__main__":
    unittest.main()
