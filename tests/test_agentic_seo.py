import functools
import http.server
import json
import os
import re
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
        plans = seo.Page("https://x.com/pricing", "<p>Team plan $50 a month.</p>")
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
