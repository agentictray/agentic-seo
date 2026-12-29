import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "agentic-seo", "scripts", "software.py")
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.dirname(SCRIPT), HERE]
import software as ch  # noqa: E402
import demo_company  # noqa: E402
import demo_usage  # noqa: E402

UTC = datetime.timezone.utc


def run_audit(kind, **kw):
    log = []
    srv, url = demo_company.serve(kind, today=datetime.date.today(), log=log)
    try:
        return ch.audit(url, pause=0, **kw), log
    finally:
        srv.shutdown()
        srv.server_close()


def spec_page(text, kind="limits"):
    return {"u": (kind, ch.Page("u", text))}


class Patterns(unittest.TestCase):
    def test_limits(self):
        for t in ("100 requests per minute", "1,000 API calls / hour", "10k requests per day", "600 rpm", "5 requests per 10 seconds", "1,000 req/min", "50 calls every 20 seconds"):
            self.assertTrue(ch.LIMIT_RE.search(t), t)
        for t in ("we answered 100 requests", "10 people per team", "call us in 5 minutes", "3 minutes per call"):
            self.assertFalse(ch.LIMIT_RE.search(t), t)

    def test_export_is_not_code(self):
        self.assertFalse(ch.EXPORT_RE.search("export type Json = string | { data: Json }"))
        self.assertTrue(ch.EXPORT_RE.search("You can export all contacts as CSV"))

    def test_price_notice_is_not_late_payment(self):
        def found(t):
            return any(ch.PRICE_CHANGE.search(m.group(0)) and not ch.LATE.search(m.group(0)) for m in ch.NOTICE_RE.finditer(t))
        self.assertTrue(found("We may increase the fees with thirty (30) days prior notice."))
        self.assertFalse(found("If fees are late for ten (10) days we may change or suspend access."))

    def test_buying_more(self):
        self.assertTrue(ch.MORE_RE.search("$20 for each 100,000 extra calls"))
        self.assertFalse(ch.MORE_RE.search("$20 per seat"))


class Links(unittest.TestCase):
    def test_domains(self):
        self.assertEqual(ch.root_domain("docs.acme.co.uk"), "acme.co.uk")
        self.assertTrue(ch.ours("https://acmestatus.com", "acme.com"))
        self.assertFalse(ch.ours("https://evil.com/acme.com", "acme.com"))

    def test_order_status_is_not_a_status_page(self):
        f = ch.classify([("/orders/status", "Order status"), ("https://status.acme.com", "Status")], "https://acme.com", "acme.com")
        self.assertEqual(f["status"], ["https://status.acme.com"])


class Outages(unittest.TestCase):
    now = datetime.datetime(2026, 12, 28, tzinfo=UTC)

    def one(self, **kw):
        i = {"name": "x", "impact": "major", "status": "resolved", "created_at": "2026-12-01T10:00:00Z", "resolved_at": "2026-12-01T15:00:00.123Z",
             "incident_updates": [{"status": "investigating", "created_at": "2026-12-01T10:00:00Z"}, {"status": "identified", "created_at": "2026-12-01T10:30:00Z"},
                                  {"status": "resolved", "created_at": "2026-12-01T15:00:00Z"}]}
        i.update(kw)
        return ch.outages({"incidents": [i]}, self.now)

    def test_longest_silence(self):
        o = self.one()[0]
        self.assertEqual((o["minutes"], o["silence"], o["silent_from"], o["open"]), (300, 270, "10:30 UTC", False))

    def test_late_first_word_counts(self):
        o = self.one(started_at="2026-12-01T03:00:00Z")[0]
        self.assertEqual((o["first_word"], o["silence"], o["minutes"]), (420, 420, 720))

    def test_postmortem_and_time_zones(self):
        ups = [{"status": "investigating", "created_at": "2026-12-01T10:00:00.000-08:00"}, {"status": "resolved", "created_at": "2026-12-01T10:20:00.000-08:00"},
               {"status": "postmortem", "created_at": "2026-12-05T10:00:00Z"}]
        o = self.one(created_at="2026-12-01T10:00:00.000-08:00", resolved_at="2026-12-01T10:20:00.000-08:00", incident_updates=ups)[0]
        self.assertEqual((o["minutes"], o["silent_from"]), (20, "18:00 UTC"))

    def test_open_old_and_maintenance(self):
        o = self.one(status="investigating", resolved_at=None, created_at="2026-12-27T00:00:00Z", incident_updates=[{"status": "investigating", "created_at": "2026-12-27T00:00:00Z"}])[0]
        self.assertTrue(o["open"])
        self.assertEqual(o["silence"], 1440)
        self.assertEqual(self.one(impact="maintenance"), [])
        self.assertEqual(self.one(created_at="2025-01-01T00:00:00Z", resolved_at="2025-01-01T01:00:00Z",
                                  incident_updates=[{"status": "resolved", "created_at": "2025-01-01T01:00:00Z"}]), [])

    def test_broken_feed(self):
        self.assertEqual(ch.outages({"incidents": [None, {}, {"incident_updates": [{"created_at": "soon"}]}]}, self.now), [])


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.before, cls.log), (cls.after, _) = run_audit("before"), run_audit("after")

    def status(self, a):
        return {int(k): p["status"] for k, p in a["points"].items()}

    def test_before(self):
        self.assertEqual(self.status(self.before), {1: "fix", 2: "fix", 3: "fix", 4: "check", 5: "check", 6: "check", 7: "check"})
        p = self.before["points"]
        self.assertIn("100 requests per minute", p["1"]["evidence"])
        self.assertIn("said nothing for 5h 42m, from 08:10 UTC", p["2"]["evidence"])
        self.assertIn('"Invalid credentials" and no next step', p["3"]["evidence"])
        self.assertIn("404 with a web page", p["3"]["evidence"])
        self.assertIn("11 API actions: 6 read, 5 write", p["5"]["evidence"])
        self.assertIsNone(p["6"]["notice"])

    def test_after(self):
        self.assertEqual(self.status(self.after), {1: "pass", 2: "pass", 3: "check", 4: "pass", 5: "check", 6: "pass", 7: "check"})
        self.assertIn("Longest silence 30 min", self.after["points"]["2"]["evidence"])

    def test_reads_only(self):
        self.assertLessEqual(len(self.log), ch.MAX_REQUESTS)
        self.assertEqual({m for m, _, _ in self.log}, {"GET"})
        for _, _, h in self.log:
            self.assertFalse({"authorization", "cookie"} & {k.lower() for k in h})

    def test_cap(self):
        rd = ch.Reader(0, limit=0)
        self.assertIn("stopped at", rd.get("https://acme.example")["error"])
        self.assertIsNone(rd.get("file:///etc/passwd")["status"])

    def test_blocked_status_page_is_not_missing(self):
        a = {"status_page": None, "status_tried": ["https://status.acme.com"], "not_read": [{"url": "https://status.acme.com", "error": "x"}], "errors": {}, "openapi": None, "login": {}}
        self.assertEqual(ch.judge(a, spec_page("hi", "home"))["2"]["status"], "check")


class Usage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        demo_usage.write(cls.dir.name)
        cls.u = ch.usage(os.path.join(cls.dir.name, "events.csv"), os.path.join(cls.dir.name, "paid.csv"))

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def names(self, key):
        return [r["account"] for r in self.u[key]]

    def test_groups(self):
        self.assertEqual(sorted(self.names("quiet")), ["Harbor Dental", "Oakline Roofing"])
        self.assertEqual(self.names("fading"), ["Marsh and Vale"])
        self.assertEqual(self.names("unused"), ["Tallow Studio"])
        self.assertEqual(self.names("one_job"), ["Brightmoor Gyms"])
        self.assertEqual([(r["account"], r["times"]) for r in self.u["hit_limit"]], [("Fernhill Legal", 640), ("Harbor Dental", 212)])

    def test_people_still_in(self):
        self.assertEqual({r["account"]: r["people_still_in"] for r in self.u["quiet"]}, {"Harbor Dental": True, "Oakline Roofing": False})

    def write(self, text):
        p = os.path.join(self.dir.name, "x.csv")
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_no_agent_column(self):
        u = ch.usage(self.write("customer_id,timestamp\na,2026-12-01T10:00:00Z\nb,1798416000\n,2026-12-01\nc,soon\n"))
        self.assertEqual((u["accounts"], u["skipped_rows"], u["agents_split"]), (2, 2, False))
        self.assertEqual(ch.judge_usage(u)["status"], "fix")

    def test_wrong_file(self):
        with self.assertRaises(SystemExit):
            ch.usage(self.write("foo,bar\n1,2\n"))

    def test_short_file_never_says_unused(self):
        u = ch.usage(self.write("account,date,via\na,2026-12-20,mcp\n"), self.write2("account,amount\na,10\nz,99\n"))
        self.assertEqual((u["unused"], u["unused_needs_90_days"]), ([], True))

    def write2(self, text):
        p = os.path.join(self.dir.name, "y.csv")
        with open(p, "w") as f:
            f.write(text)
        return p


class Report(unittest.TestCase):
    def folder(self, findings=None, renewal=()):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        a, _ = run_audit("before")
        ch.save(d.name, "audit.json", json.dumps(a))
        if findings:
            ch.save(d.name, "findings.json", json.dumps(findings))
        for i, t in enumerate(renewal, 1):
            ch.save(os.path.join(d.name, "renewal"), f"{i}.md", t)
        return d.name

    def test_evidence_is_required(self):
        r = ch.build(self.folder({"points": {"4": {"status": "pass"}, "5": {"status": "great", "evidence": "x"}, "6": {"status": "fix", "evidence": "No export."}}}))
        self.assertEqual([r["points"][k]["status"] for k in "456"], ["check", "check", "fix"])
        self.assertEqual(sum(n.startswith("Point ") for n in r["notes"]), 2)

    def test_renewal_counts_only_real_answers(self):
        good = "**DECISION:** leave\nREASON: 5,000 calls a day\nFACT: x\nPAGE: y\nMOVE TO: Acme\n"
        r = ch.build(self.folder(renewal=[good, "DECISION: stay\nREASON: it works", "I think they should go", "DECISION: stay, cut back or leave", "DECISION: [stay, cut back or leave]"]))
        t = " ".join(ch.to_text(r).split())
        self.assertIn("2 fresh agents", t)
        self.assertIn("1 would leave you and 1 would stay", t)
        self.assertIn("renewal/3.md: no DECISION line", t)

    def test_a_fix_alone_keeps_the_evidence(self):
        r = ch.build(self.folder({"product": "Pipewren", "points": {"2": {"fix": "Post every 30 minutes."}}}))
        self.assertEqual((r["site"], r["points"]["2"]["status"], r["points"]["2"]["fix"]), ("Pipewren", "fix", "Post every 30 minutes."))
        self.assertIn("5h 42m", r["points"]["2"]["evidence"])

    def test_one_row_per_account_most_urgent_first(self):
        d = self.folder()
        demo_usage.write(d)
        ch.save(d, "usage.json", json.dumps(ch.usage(os.path.join(d, "events.csv"), os.path.join(d, "paid.csv"))))
        rows = next(s[3] for s in ch.sections(ch.build(d)) if s[0].startswith("Write to"))
        self.assertEqual([x[0] for x in rows], ["Harbor Dental", "Oakline Roofing", "Tallow Studio", "Fernhill Legal", "Marsh and Vale", "Brightmoor Gyms"])
        self.assertIn("Its agent stopped on 3 Dec, people still use it. Hit your limit 212 times, 27 Nov to 3 Dec", rows[0][1])

    def test_next_month(self):
        self.assertEqual([ch.later(x) for x in ("2026-12-28", "2027-01-31", "2026-11-30")], ["2027-01-28", "2027-02-28", "2026-12-30"])

    def test_html_is_escaped(self):
        r = ch.build(self.folder({"gaps": [{"job": "<script>alert(1)</script>", "api": "No"}]}))
        self.assertNotIn("<script>alert", ch.to_html(r))
        self.assertNotIn("<script>alert", ch.to_markdown(r))

    def test_command_line(self):
        d = self.folder()
        os.makedirs(os.path.join(d, "fixes"))
        ch.save(os.path.join(d, "fixes"), "limits.md", "ASK THE OWNER: price")
        out = subprocess.run([sys.executable, SCRIPT, "report", "--out", d], capture_output=True, text=True, check=True).stdout
        self.assertIn("An agent has 3 reasons to leave you, 4 still to check", out)
        flat = " ".join(out.split())
        self.assertIn("1 gap for you to fill in 1 file", flat)
        self.assertIn("The renewal test wasn't run", flat)
        self.assertIn("No usage file", flat)
        self.assertTrue(os.path.exists(os.path.join(d, "report.html")))
        with open(os.path.join(d, "summary.json"), encoding="utf-8") as f:  # the main report shows this
            self.assertEqual(len(json.load(f)["reasons"]), 3)


class Copy(unittest.TestCase):
    def test_no_dashes_and_links_exist(self):
        root = os.path.join(HERE, "..", "skills", "agentic-seo")
        for d, _, names in os.walk(root):
            for n in names:
                if n.endswith((".md", ".py", ".yaml")):
                    with open(os.path.join(d, n), encoding="utf-8") as f:
                        text = f.read()
                    self.assertFalse("\u2014" in text.replace("\u2013\u2014\u00b7", ""), n)  # one regex lists dashes on purpose
                    if n.endswith(".py"):
                        continue
                    for ref in ch.re.findall(r"\]\(((?!https?:|#)[^)\s]+?\.md)\)", text):
                        self.assertTrue(os.path.exists(os.path.join(d, ref)), f"{n}: {ref}")


if __name__ == "__main__":
    unittest.main()
