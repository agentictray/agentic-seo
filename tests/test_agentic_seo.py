import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "agentic-seo", "scripts", "agentic_seo.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
import agentic_seo as seo  # noqa: E402


class Quiet(http.server.SimpleHTTPRequestHandler):
    refuse = ()

    def log_message(self, *a):
        pass

    def do_GET(self):
        if any(b in self.headers.get("User-Agent", "") for b in self.refuse):
            self.send_error(403)
        else:
            super().do_GET()


def serve(folder, refuse=()):
    handler = type("H", (Quiet,), {"refuse": refuse})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(handler, directory=os.path.join(HERE, folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


def run_audit(folder, refuse=(), probe=True):
    srv, url = serve(folder, refuse)
    try:
        return seo.audit(url, probe=probe, pause=0)
    finally:
        srv.shutdown()
        srv.server_close()


class Robots(unittest.TestCase):
    def ok(self, text, bot, path):
        return seo.robots_allows(seo.parse_robots(text), bot, "https://x.com" + path)[0]

    def test_own_group_replaces_star(self):
        t = "User-agent: *\nDisallow: /\n\nUser-agent: OAI-SearchBot\nAllow: /"
        self.assertTrue(self.ok(t, "OAI-SearchBot", "/a"))
        self.assertFalse(self.ok(t, "Bingbot", "/a"))

    def test_longest_match_and_tie(self):
        t = "User-agent: *\nDisallow: /shop\nAllow: /shop/public\nAllow: /x\nDisallow: /x"
        self.assertTrue(self.ok(t, "Bingbot", "/shop/public/1"))
        self.assertFalse(self.ok(t, "Bingbot", "/shop/1"))
        self.assertTrue(self.ok(t, "Bingbot", "/x"))

    def test_wildcards_and_end(self):
        t = "User-agent: *\nDisallow: /*.pdf$\nDisallow: /*?sort="
        self.assertFalse(self.ok(t, "Bingbot", "/a/b.pdf"))
        self.assertTrue(self.ok(t, "Bingbot", "/a/b.pdf.html"))
        self.assertFalse(self.ok(t, "Bingbot", "/list?sort=price"))

    def test_empty_disallow_comments_and_shared_group(self):
        t = "User-agent: A\nUser-agent: Bingbot # note\nDisallow:\n"
        self.assertTrue(self.ok(t, "Bingbot", "/"))

    def test_fix_opens_bots_and_keeps_private_paths(self):
        t = "User-agent: *\nDisallow: /\nDisallow: /admin\n"
        new = seo.robots_fix(seo.parse_robots(t), ["OAI-SearchBot"], ["https://x.com/", "https://x.com/pricing"])
        self.assertTrue(self.ok(new, "OAI-SearchBot", "/pricing"))
        self.assertFalse(self.ok(new, "OAI-SearchBot", "/admin/users"))


class Prices(unittest.TestCase):
    def test_prices_not_funding(self):
        self.assertEqual(seo.PRICE_RE.search("We raised $20M. Plans from $29/month").group(0), "$29")
        self.assertIsNone(seo.PRICE_RE.search("over $5 billion processed"))
        self.assertEqual(seo.PRICE_RE.search("solo 1.299,00 €").group(0), "1.299,00 €")

    def test_free_tier(self):
        self.assertTrue(seo.price_in_text("Start free, then pay", "0"))
        self.assertTrue(seo.price_in_text("now $1,299.00", "1299"))
        self.assertFalse(seo.price_in_text("now $1,299.00", "299"))


class Shop(unittest.TestCase):
    def test_before(self):
        data, fixes = run_audit("shop-before")
        p = data["points"]
        self.assertEqual(data["business_type"], "shop")
        self.assertEqual([p[n]["status"] for n in "156"], ["fix", "fix", "fix"])
        self.assertEqual(p["1"]["blocked_bots"], ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"])
        self.assertIn("No price", " ".join(p["5"]["problems"]))
        self.assertIn("no label", " ".join(p["6"]["problems"]))
        self.assertGreaterEqual(len(p["3"]["vague_claims"]), 3)
        self.assertIn("Disallow: /admin", fixes["robots.txt"])
        self.assertNotIn("129", fixes["structured-data.html"])  # never invents a price it could not read

    def test_after(self):
        p = run_audit("shop-after")[0]["points"]
        self.assertEqual([p[n]["status"] for n in "156"], ["pass", "pass", "pass"], json.dumps(p, indent=1))
        facts = " ".join(p["5"]["evidence"])
        self.assertIn('"$129.00, free shipping in the US."', facts)  # whole sentences, not cut words
        self.assertIn("30-day returns", facts)

    def test_firewall_is_reported_as_unconfirmed(self):
        p = run_audit("shop-after", refuse=("OAI-SearchBot",))[0]["points"]["1"]
        self.assertEqual(p["status"], "check")
        self.assertIn("OAI-SearchBot", p["to_confirm"][0])

    def test_unreachable(self):
        self.assertIn("error", seo.audit("http://127.0.0.1:9", pause=0)[0])


class Format(unittest.TestCase):
    def test_skill_file_follows_the_open_spec(self):
        root = os.path.join(HERE, "..", "skills", "agentic-seo")
        with open(os.path.join(root, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        head = dict(line.split(": ", 1) for line in text.split("---")[1].strip().splitlines())
        self.assertEqual(head["name"], os.path.basename(os.path.abspath(root)))
        self.assertLessEqual(len(head["description"]), 1024)
        self.assertLessEqual(len(head["compatibility"]), 500)
        self.assertLess(len(text.splitlines()), 500)
        for link in re.findall(r"\]\((references/[^)]+)\)", text):
            self.assertTrue(os.path.exists(os.path.join(root, link)), link)


class Details(unittest.TestCase):
    def test_shortcut_keys_are_not_link_text(self):
        self.assertEqual(seo.Page("https://x.com/", '<a href="/go">Start free<kbd>S</kbd></a>').links, [("/go", "Start free")])

    def test_software_license_is_not_a_trust_fact(self):
        p = seo.Page("https://x.com/", "<p>All features are MIT licensed. Guaranteed availability.</p>")
        facts = seo.point_proof({"home": p})["trust_facts"]
        self.assertIsNone(facts["security or certification"])
        self.assertIsNone(facts["warranty or guarantee"])

    def test_untested_firewall_is_not_a_pass(self):
        self.assertEqual(run_audit("shop-after", probe=False)[0]["points"]["1"]["status"], "check")


class RivalPrices(unittest.TestCase):
    def test_a_rivals_price_is_not_yours(self):
        home = seo.Page("https://x.com/", "<p>Prices are quoted on a call.</p>")
        vs = seo.Page("https://x.com/alternatives/clay", "<p>Clay costs $50 a month.</p>")
        self.assertEqual(seo.point_facts({"home": home, "page": vs}, "software")["status"], "fix")
        plans = seo.Page("https://x.com/pricing", "<p>Team plan $50 a month. Cancel any time.</p>")
        self.assertEqual(seo.point_facts({"home": home, "pricing": plans}, "software")["status"], "pass")

    def test_waitlist_is_a_dead_end(self):
        home = seo.Page("https://x.com/", '<a href="#go">Request invite</a><button>Join the waitlist</button>')
        links = seo.classify_links(home, "x.com")
        self.assertEqual(seo.point_buy({"home": home}, links, "software", "x.com")["status"], "fix")


class RealStores(unittest.TestCase):
    """Things that went wrong on real shops."""

    def test_a_product_comes_before_a_gift_card(self):
        links = [{"url": "https://x.com/products/gift-card", "text": "Gift Card"}, {"url": "https://x.com/products/mug", "text": "Mug"}]
        self.assertEqual(seo.pick("product", links)["text"], "Mug")

    def test_tracking_tags_are_dropped(self):
        self.assertEqual(seo.tidy("https://x.com/faq?trafficSource=footer&color=red#top"), "https://x.com/faq?color=red")

    def test_free_shipping_banner_is_not_a_returns_page(self):
        p = seo.Page("https://x.com/", '<a href="/collections/all">Free shipping over $100</a><a href="/pages/returns">Returns</a>')
        self.assertEqual([l["url"] for l in seo.classify_links(p, "x.com")["returns"]], ["https://x.com/pages/returns"])

    def test_products_listed_only_in_structured_data(self):
        p = seo.Page("https://x.com/shop/all", '<a href="/shop/all">Shop</a><script type="application/ld+json">{"@type":"ItemList",'
                     '"itemListElement":[{"@type":"ListItem","name":"Coat","url":"https://x.com/women/coat"}]}</script>')
        self.assertEqual(seo.classify_links(p, "x.com")["product"][0]["text"], "Coat")

    def test_the_price_is_the_products_own(self):
        p = seo.Page("https://x.com/p", "<p>Free shipping on orders over $100</p><p>Free kit ($50 value)</p><h1>Mug</h1><p>$38.00</p>")
        self.assertEqual(seo.own_price(p).group(0), "$38.00")

    def test_legal_text_is_not_a_reason_to_trust(self):
        p = seo.Page("https://x.com/", "<p>We cannot guarantee its absolute security.</p><p>Send any Claimant Notice by certified mail.</p>")
        self.assertFalse(any(seo.point_proof({"home": p})["trust_facts"].values()))

    def test_a_link_to_the_policy_is_not_the_terms(self):
        page = lambda s: {"product": seo.Page("https://x.com/products/mug", f"<h1>Mug</h1><p>$38.00 In stock</p><p>{s}</p>")}
        self.assertIn("how many days", seo.point_facts(page("Refund policy"), "shop")["problems"][0])
        self.assertEqual(seo.point_facts(page("Returns within 30 days"), "shop")["status"], "pass")

    def test_hidden_fields_need_no_label(self):
        p = seo.Page("https://x.com/cart", '<select name="helper" style="display: none !important;"></select><input name="q" hidden>')
        self.assertEqual(p.unlabelled(), [])


class Answers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.put("questions.json", json.dumps({"brand": "Northbeam", "also_called": ["Arc Lamp"], "questions": ["Best lamp?", "Lamp for calls?", "Cheap lamp?"]}))

    def put(self, name, text):
        seo.write(os.path.join(self.dir, name), text)

    def answer(self, where, picks, body):
        self.put(f"answers/{where}.md", f"picks: {picks}\n\n{body}")

    def test_only_picks_that_are_in_the_answer_count(self):
        self.answer("2026-12-24/claude/q1-1", "BenQ; Dyson", "Get the BenQ. https://www.a.com/best?x=1 and https://amp.a.com/best/.")
        self.answer("2026-12-24/claude/q1-2", "Arc Lamp", "Get the Arc Lamp.")
        self.answer("2026-12-24/claude/q1-3", "none", "Skip Northbeam.")
        ans = seo.read_answers(self.dir)
        month = seo.tracker(ans)[0]["months"][0]
        self.assertEqual((dict(month["picks"]), month["named"], month["answers"]), ({"BenQ": 1, "Northbeam": 1}, 2, 3))
        self.assertIn('"Dyson" is not in the answer', ans["notes"][0])
        self.assertEqual(seo.pages_read(ans), [("a.com/best", 1)])

    def test_part_of_a_word_is_not_a_name(self):
        self.assertFalse(seo.says("The archive lamps", ["Arc", "Lamp"]))
        self.assertTrue(seo.says("the arc lamp.", ["Arc Lamp"]))

    def test_badly_saved_answers_are_reported(self):
        self.answer("2026-12-24/claude/q9-1", "BenQ", "BenQ")
        self.put("answers/2026-12-24/claude/q1-1.md", "Get the BenQ.")
        self.put("answers/2026-12-24/q1-1.md", "picks: BenQ\nBenQ")
        self.assertIsNone(seo.read_answers(self.dir))
        self.answer("2026-12-24/claude/q1-2", "BenQ", "BenQ")
        self.assertEqual(len(seo.read_answers(self.dir)["notes"]), 3)

    def test_months_compare_only_the_questions_asked_in_both(self):
        for run in (1, 2):
            self.answer(f"2026-12-24/claude/q1-{run}", "BenQ", "BenQ")
            self.answer(f"2027-01-24/claude/q1-{run}", "BenQ; Northbeam", "BenQ or Northbeam")
            self.answer(f"2027-01-24/claude/q2-{run}", "Northbeam", "Northbeam")
        t = seo.tracker(seo.read_answers(self.dir))[0]
        self.assertEqual(seo.tracker_table(t, "Northbeam"), (["", "24 Dec", "24 Jan"], [["BenQ", "2 of 2", "2 of 2"], ["You", "0 of 2", "2 of 2"]]))
        self.assertEqual(t["shared"], [1])

    def test_next_month(self):
        self.assertEqual([seo.next_month(d) for d in ("2026-12-24", "2027-01-31", "2026-11-05")], ["2027-01-24", "2027-02-28", "2026-12-05"])

    def test_answers_can_fail_step_7_but_never_pass_it(self):
        self.answer("2026-12-24/claude/q1-1", "BenQ", "BenQ")
        ans = seo.read_answers(self.dir)
        settled = seo.from_answers(ans, seo.extras(self.dir, {}, ans))
        self.assertEqual(seo.merge({}, {}, settled)[0][7]["why"], "Claude named you in 0 of 1 answers.")
        self.answer("2026-12-24/claude/q1-1", "Northbeam", "Northbeam")
        ans = seo.read_answers(self.dir)
        self.assertEqual(seo.from_answers(ans, seo.extras(self.dir, {}, ans)), {})

    def test_no_file_no_ready_and_no_pick_no_rival(self):
        self.answer("2026-12-24/claude/q1-1", "BenQ", "BenQ")
        self.put("fixes/pages/1.md", "x")
        x = seo.extras(self.dir, {"rival": {"name": "Sony", "rows": [{"what": "Price"}]}, "plan": [{"question": 1, "file": "pages/1.md"}, {"question": 2, "file": "pages/2.md"}, {"question": 7}],
                                  "pitches": [{"to": "A list", "file": "pitches/1.md"}]}, seo.read_answers(self.dir))
        self.assertEqual((x["rival"], [p["file"] for p in x["plan"]], x["pitches"][0]["file"]), ({}, ["pages/1.md", ""], ""))
        self.assertEqual(x["plan"][0]["picked"], "BenQ first, 1 of 1")
        self.assertEqual(len(x["notes"]), 4)

    def test_own_words_are_scored_apart(self):
        self.put("questions.json", json.dumps({"brand": "Northbeam", "category_words": ["lamp"], "questions": ["Best lamps?", "I look dark on calls"]}))
        self.answer("2026-12-24/claude/q1-1", "BenQ", "BenQ")
        self.answer("2026-12-24/claude/q2-1", "none", "Face a window.")
        ans = seo.read_answers(self.dir)
        self.assertEqual([(t["own_words"], t["shared"], t["months"][0]["nobody"]) for t in seo.tracker(ans)], [(False, [1], 0), (True, [2], 1)])
        self.assertEqual(seo.from_answers(ans, seo.extras(self.dir, {}, ans))[7], "Claude named you in 0 of 1 answers.")

    def test_every_way_to_lose(self):
        self.put("questions.json", json.dumps({"brand": "Northbeam", "site": "https://www.northbeam.example/", "questions": ["Best lamp?"]}))
        cases = {"picked": ("Northbeam", "Northbeam"), "passed over": ("BenQ", "BenQ, not Northbeam"), "rivals": ("BenQ", "BenQ"), "nobody": ("none", "A window"),
                 "source only": ("BenQ", "BenQ https://northbeam.example/faq"), "wrong": ("BenQ", "wrong: price\n\nBenQ. Northbeam costs $5.")}
        for i, (picks, body) in enumerate(cases.values(), 1):
            self.answer(f"2026-12-24/claude/q1-{i}", picks, body)
        ans = seo.read_answers(self.dir)
        self.assertEqual([seo.loss(r, ans) for r in ans["rows"]], list(cases))

    def test_searches_are_not_the_answer(self):
        body = "Get a BenQ.\n\nSearches:\n1. best lamp Sony vs BenQ\n2. lamp price\n\nPages used:\n- https://a.com/x"
        self.answer("2026-12-24/claude/q1-1", "BenQ; Sony", body)
        self.answer("2026-12-24/claude/q1-2", "Sony", "Get a Sony.")
        ans = seo.read_answers(self.dir)
        self.assertEqual(ans["rows"][0]["picks"], ["BenQ"])
        self.assertEqual((ans["rows"][0]["searches"], ans["rows"][0]["pages"]), (["best lamp Sony vs BenQ", "lamp price"], ["a.com/x"]))
        self.assertEqual(seo.added_names(ans), (1, [("BenQ", 1), ("Sony", 1)]))

    def test_the_report_works_before_any_ai_is_asked(self):
        self.put("audit.json", json.dumps({"site": "x", "date": "2026-12-24", "points": {}}))
        self.put("findings.json", json.dumps({"plan": [{"question": 2}], "rival": {"name": "BenQ", "rows": [{"what": "Price", "them": "$1", "you": "$2"}]},
                                              "pages": [{"url": "https://a.com", "names": ["BenQ", "Dyson"]}, {"url": "https://b.com", "names": ["BenQ"]}]}))
        got = subprocess.run([sys.executable, SCRIPT, "report", "--out", self.dir], capture_output=True, text=True, check=True).stdout
        for part in ("WHO THE LISTS NAME", "BenQ            2 of 2", "You             0 of 2", "PAGES A SEARCH FINDS", "Lamp for calls?", "BENQ NEXT TO YOU"):
            self.assertIn(part, got)
        self.assertNotIn("0x", got)
        self.assertNotIn("WHY AI PICKS", got)


class Facts(unittest.TestCase):
    def page(self, url, text):
        return seo.Page("https://x.com" + url, f"<p>{text}</p>")

    def test_two_return_windows(self):
        got = seo.disagreements({"a": self.page("/faq", "You have 14 days to return it."), "b": self.page("/ship", "30-day returns.")})
        self.assertEqual(got, [{"fact": "Returns", "says": [{"value": "14 days", "page": "/faq"}, {"value": "30 days", "page": "/ship"}]}])

    def test_a_policy_with_two_windows_is_not_a_conflict(self):
        self.assertEqual(seo.disagreements({"a": self.page("/p", "30-day returns."), "b": self.page("/r", "Sale items: 14-day returns. The rest: 30-day returns.")}), [])

    def test_a_short_plain_page_is_not_empty(self):
        self.assertFalse(self.page("/ship", "Two lines.").scripted)
        self.assertTrue(seo.Page("https://x.com", "<div id=app></div><script src=a.js></script>").scripted)

    def test_log_shows_only_visits_for_a_person(self):
        lines = ['1.1.1.1 - - [24/Dec/2026] "GET /pricing?x=1 HTTP/1.1" 200 10 "-" "Mozilla/5.0; ChatGPT-User/1.0"',
                 '1.1.1.1 - - [24/Dec/2026] "GET /old HTTP/1.1" 404 10 "-" "Claude-User/1.0"',
                 '1.1.1.1 - - [24/Dec/2026] "GET /pricing HTTP/1.1" 200 10 "-" "GPTBot/1.2"']
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "access.log")
            seo.write(path, "\n".join(lines))
            out = subprocess.run([sys.executable, SCRIPT, "log", path], capture_output=True, text=True, check=True).stdout
        self.assertIn("1  /pricing", out)
        self.assertIn("DEAD PAGES THEY HIT, redirect these\n    1  /old", out)


class DemoStore(unittest.TestCase):
    def test_the_published_output_is_what_the_script_prints(self):
        demo = os.path.join(HERE, "..", "examples", "demo-store")
        for run, score in (("before", "0 of 7"), ("after", "5 of 7")):
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, run)
                shutil.copytree(os.path.join(demo, run), out)
                got = subprocess.run([sys.executable, SCRIPT, "report", "--out", out], capture_output=True, text=True, check=True)
                with open(os.path.join(demo, run, "output.txt"), encoding="utf-8") as f:
                    self.assertEqual(got.stdout.split("\nReport:")[0], f.read().split("\nReport:")[0])
                self.assertIn(score, got.stdout)
                self.assertEqual(got.stderr, "")


class Report(unittest.TestCase):
    def test_findings_need_evidence_and_html_is_escaped(self):
        data = {"site": "x.com", "date": "2026-01-02", "points": {"5": {"status": "fix", "problems": ["<script>alert(1)</script>"]}}}
        points, problems = seo.merge(data, {"points": {"2": {"status": "pass"}, "4": {"status": "fix", "evidence": "none of 5 lists"}}})
        self.assertEqual((points[2]["status"], points[4]["status"]), ("check", "fix"))
        self.assertEqual(len(problems), 1)
        page = seo.to_html(data, points, seo.fix_first(points, {}), [], [])
        self.assertNotIn("<script>alert", page)

    def test_command_line_end_to_end(self):
        srv, url = serve("shop-before")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "agentic-seo")
            subprocess.run([sys.executable, SCRIPT, "audit", url, "--no-bot-check", "--out", out], check=True, capture_output=True)
            r = subprocess.run([sys.executable, SCRIPT, "report", "--out", out], check=True, capture_output=True, text=True)
            self.assertIn("0 of 7 (4 to check)", r.stdout)
            for f in ("report.html", "report.md", "history.json", "fixes/robots.txt", "fixes/structured-data.html"):
                self.assertTrue(os.path.exists(os.path.join(out, f)), f)
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    unittest.main()
