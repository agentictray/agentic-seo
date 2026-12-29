#!/usr/bin/env python3
"""agentic-seo, your site only: does your own website answer what a buyer's AI asks?

  python3 site_only.py questions shop            print a set of questions with the prompt for a fresh agent
  python3 site_only.py check                     open each page in site-answers.json and check that the quote is really there
  python3 site_only.py headline mystore.com      print your headline with your name hidden, ready for a fresh agent

Standard library only. Reads public pages, one request for each address, and sends no telemetry.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse

import agentic_seo as seo

SETS = {
    "shop": ("After the sale", ["What does shipping cost, and when does it arrive?", "How many days do I have to send it back?", "Can I return it if I opened it?",
                                "Who pays for the return?", "Can I cancel the order, and by when?"]),
    "buyer": ("Before the sale", ["What does it cost in total?", "What are the limits?", "Which tools does it work with?", "Can I get my money back?", "Who is it for, and who should not buy it?"]),
    "company": ("A company buyer", ["What does it cost at our size?", "Can we set a limit on what it can spend or cost in a month?", "Is our data used to train AI?",
                                    "Is there a log of who did what, and can we export it?", "Which security report or certificate can we read?", "Can we pay by invoice?",
                                    "How do we leave, and what happens to our data?"]),
    "customer": ("A customer who wants to pay less", ["Is there a smaller plan, and what does it cost?", "Can I pause instead of cancel?", "What do I save if I pay by the year?",
                                                      "How do I cancel, and until when?", "What happens to my data after I cancel?"]),
}
PROMPT = """Open {site}. Use only this website: no search, no other site, nothing you already know.

{questions}

For each question, copy the exact sentence that answers it and the address of the page it's on.
No sentence says it? Write MISSING. Don't guess, and don't put two sentences together.
Only read pages. Don't log in, don't sign up and don't fill in a form.

Answer like this, one block for each question:
QUESTION: [number]
QUOTE: [the exact sentence, or MISSING]
PAGE: [the address]"""
HEADLINE_PROMPT = """This is the top of a company's website. I took the name out.

{text}

Only from these lines, answer in three lines. Write "can't tell" when they don't say it. Don't guess.
SELLS: [what they sell]
FOR: [who it's for]
COSTS: [what it costs]"""


def flat(text):
    """Text for comparing quotes: same quotes, same dashes, no double spaces, no case."""
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", text).strip(" \"'.").lower()


def judge(quote, page, robots, url):
    """(status, note) for one quote on one page that was read."""
    out = [b for b in seo.SEARCH_BOTS if not seo.robots_allows(robots, b, url)[0]]
    if flat(quote) in flat(page.text):
        if out:
            return "blocked", f"The answer is there, but your robots.txt keeps {'all 8 AI bots we check' if len(out) == len(seo.SEARCH_BOTS) else ', '.join(out)} off that page."
        return "yes", ""
    if len(flat(quote)) > 11 and flat(quote) in flat(re.sub(r"<[^>]+>|\\n", " ", page.body)) or page.words < 100 and page.scripted:
        return "script", "It shows up only after JavaScript runs. Many AI crawlers never see it."
    return "wrong", "That sentence isn't on that page, so it doesn't count."


def check(data, pause=0.5, log=lambda s: None):
    """Fill in a status for every answer. A quote counts only when the page says it, word for word."""
    pages, robots, rows = {}, {}, []
    for a in data.get("answers") or []:
        if not isinstance(a, dict) or not a.get("question"):
            continue
        quote, url = seo.clean(str(a.get("quote") or "")), str(a.get("url") or "")
        row = {"set": a.get("set") or "Your site", "question": seo.clean(str(a["question"])), "quote": "", "url": url, "note": ""}
        rows.append(row)
        if not quote or flat(quote) == "missing":
            row.update(status="missing", url="")
            continue
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https"):
            row.update(status="wrong", note="No page address, so it doesn't count.")
            continue
        base = f"{parts.scheme}://{parts.netloc}"
        if base not in robots:
            log(f"reading {base}/robots.txt")
            r = seo.fetch(base + "/robots.txt")
            robots[base] = seo.parse_robots(r["body"]) if r["status"] == 200 and r["body"].lstrip()[:1] != "<" else []
        url = seo.tidy(url)
        if not seo.robots_allows(robots[base], "agentic-seo-audit", url)[0]:
            closed = [b for b in seo.SEARCH_BOTS if not seo.robots_allows(robots[base], b, url)[0]]
            row.update(status="blocked" if closed else "unread", quote=quote, note="Your robots.txt keeps AI off this page, so most never read it. Put the answer on a page they can open." if closed
                       else "robots.txt asks this tool to stay out. Open the page and check it by hand.")
            continue
        if url not in pages:
            time.sleep(pause)
            log(f"reading {url}")
            r = seo.fetch(url)
            pages[url] = seo.Page(r["url"], r["body"]) if r["status"] and r["status"] < 400 else r
        if isinstance(pages[url], dict):
            row.update(status="unread", quote=quote, note=f"The page answered {pages[url]['status'] or pages[url]['error']}. Open it and check by hand.")
            continue
        row["status"], row["note"] = judge(quote, pages[url], robots[base], url)
        row["quote"] = quote if row["status"] != "wrong" else ""
    return {**{k: v for k, v in data.items() if k != "answers"}, "answers": rows}


def headline(site, hide=()):
    """The h1 and the two lines after it, with the company's names taken out."""
    r = seo.fetch(seo.full_url(site))
    if r["status"] is None or r["status"] >= 400:
        raise SystemExit(f"Could not read {site}: {r['status'] or r['error']}")
    page = seo.Page(r["url"], r["body"])
    h1 = next((t for tag, t in page.headings if tag == "h1" and t), "")
    rows = [seo.clean(x) for x in page.text.split("\n") if seo.clean(x)]
    at = next((i for i, x in enumerate(rows) if h1 and (x == h1 or h1.startswith(x))), None)
    if at is None:
        raise SystemExit("No headline (h1) in the page's text. That's a finding: an agent has to guess what you sell.")
    rest, i = [], at
    while i < len(rows) and len(seo.clean(" ".join(rows[at:i + 1]))) <= len(h1):  # a headline can be cut in pieces
        i += 1
    rest = [x if len(x) <= 200 else re.split(r"(?<=[.!?]) ", x)[0][:200] for x in rows[i:] if len(x.split()) > 3][:2]
    host = (urllib.parse.urlsplit(page.url).hostname or "").removeprefix("www.").split(".")[0]
    names = sorted({n for n in [page.meta.get("og:site_name", ""), host, *hide] if len(n) > 2}, key=len, reverse=True)
    text = "\n".join([h1] + rest)
    for n in names:
        text = re.sub(rf"(?<!\w){re.escape(n)}(?!\w)", "[name]", text, flags=re.I)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(prog="site_only.py", description="Check what your own website answers.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("questions", help="print a set of questions, with the prompt for a fresh agent")
    q.add_argument("set", choices=sorted(SETS))
    q.add_argument("--site", default="[ADDRESS]")
    c = sub.add_parser("check", help="open each page in site-answers.json and check the quote is there")
    c.add_argument("--out", default="agentic-seo")
    h = sub.add_parser("headline", help="print the headline with the name hidden")
    h.add_argument("site")
    h.add_argument("--hide", action="append", default=[], help="another name to take out, such as the product's; repeat if needed")
    x = ap.parse_args(argv)
    if x.cmd == "questions":
        name, asks = SETS[x.set]
        print(f"set: {name}\n\n" + PROMPT.format(site=x.site, questions="\n".join(f"{i}. {t}" for i, t in enumerate(asks, 1))))
        return 0
    if x.cmd == "headline":
        print(HEADLINE_PROMPT.format(text=headline(x.site, x.hide)))
        return 0
    path = os.path.join(x.out, "site-answers.json")
    try:
        data = seo.load(path, None)
    except ValueError as e:
        raise SystemExit(f"{path} is not valid JSON: {e}")
    if not isinstance(data, dict):
        raise SystemExit(f"No {path} yet. Ask the questions first.")
    done = check(data, log=lambda s: print(s, file=sys.stderr))
    seo.write(os.path.join(x.out, "site-checked.json"), json.dumps(done, indent=2, ensure_ascii=False))
    for name, n, rows in seo.site_groups(done):
        print(f"\n{name}: {n} of {len(rows)} answered")
        for r in rows:
            print(f"  {seo.SITE_WORDS[r['status']]:<8} {r['question']}" + (f"\n           \"{r['quote']}\"" if r["quote"] else "") + (f"\n           {r['note']}" if r["note"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
