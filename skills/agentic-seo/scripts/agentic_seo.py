#!/usr/bin/env python3
"""agentic-seo: check if AI agents can find a site, pick it and buy from it.

  python3 agentic_seo.py audit  mystore.com          read the site, write agentic-seo/audit.json and fixes/
  python3 agentic_seo.py answers                     count who the saved AI answers pick, and which pages they read
  python3 agentic_seo.py log access.log              show the pages AI opens for a person who is asking right now
  python3 agentic_seo.py report                      merge it all with findings.json, write the report

Standard library only. Reads public pages, sends up to 20 requests with a
pause between them, never logs in, never submits a form, sends no telemetry.
"""
import argparse
import collections
import csv
import datetime
import html
import json
import os
import re
import sys
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser

VERSION = "1.2.2"
TOOL_UA = "Mozilla/5.0 (compatible; agentic-seo-audit/1.2)"
POINTS = {
    1: "Stop blocking them",
    2: "Answer the exact question",
    3: "Show you're safe to buy from",
    4: 'Get on the "best X" lists',
    5: "Put returns next to the price",
    6: "Let agents check out as a guest",
    7: "Send an agent to buy from you",
}
STATUSES = ("pass", "fix", "check")

# Crawlers that decide whether a page can appear in AI answers.
SEARCH_BOTS = {
    "OAI-SearchBot": "ChatGPT search", "ChatGPT-User": "ChatGPT opening a page for a user",
    "Claude-SearchBot": "Claude search", "Claude-User": "Claude opening a page for a user",
    "PerplexityBot": "Perplexity search", "Perplexity-User": "Perplexity opening a page for a user",
    "Googlebot": "Google, AI Overviews and AI Mode", "Bingbot": "Bing and Copilot",
}
# Crawlers that collect training data. Blocking them is the owner's choice.
TRAINING_BOTS = ("GPTBot", "ClaudeBot", "Google-Extended", "CCBot", "Applebot-Extended")
PROBE_UAS = {
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}
CHALLENGE = re.compile(r"verify you are (?:a )?human|access denied|just a moment\.\.\.|attention required|"
                       r"unusual traffic|are you a robot|cf-chl|enable javascript and cookies to continue", re.I)
CAPTCHA = re.compile(r"google\.com/recaptcha|recaptcha/api\.js|hcaptcha\.com|challenges\.cloudflare\.com/turnstile|"
                     r"cf-turnstile|g-recaptcha|arkoselabs", re.I)

CURRENCY = r"(?:US\$|C\$|A\$|[$€£¥₹]|\b(?:USD|EUR|GBP|CHF|CAD|AUD)\b)"
NUM = r"\d(?:[\d.,]*\d)?"
NOT_BIG = r"(?!\s?(?:[MBKmbk]\b|bn\b|[Mm]illion|[Bb]illion|[Tt]housand|[Tt]rillion))(?![\d])"
PRICE_RE = re.compile(rf"{CURRENCY}\s?{NUM}{NOT_BIG}|\b{NUM}\s?(?:€|£|USD\b|EUR\b|GBP\b|CHF\b)")
STOCK_RE = re.compile(r"\bin stock\b|\bout of stock\b|\bsold out\b|\bonly \d+ left\b|\bavailable now\b|\bships (?:today|tomorrow|in \d+)", re.I)
RETURNS_RE = re.compile(r"\b\d{1,3}[- ]days? (?:free )?(?:returns?|refund|money|to return)|\bfree returns\b|\bmoney[- ]back\b|"
                        r"\breturns? (?:(?:accepted )?within|for|(?:policy|window) (?:is|of)) \d+ days\b", re.I)
RETURNS_LINK = re.compile(r"\b(?:returns?|refund) policy\b|\breturns? (?:&|and) exchanges?\b", re.I)
# Prices that are not the price of the thing on the page: "orders over $100", "save $20", "$50 value".
PROMO_BEFORE = re.compile(r"(?:\b(?:over|above|under|save|off|spend|up to|worth|shipping|subtotal|total)|\()[\s:]*$", re.I)
PROMO_AFTER = re.compile(r"\s*(?:value\b|off\b|or more\b|and up\b|minimum\b)", re.I)
GIFT = re.compile(r"gift[-_ ]?card|e-?gift|voucher|donation|sample|protection", re.I)
TRACKING = re.compile(r"^(?:utm_\w+|\w*source|tracker|ref|referrer|gclid|fbclid)$", re.I)
LEGAL = re.compile(r"\b(?:arbitration|claimant|liabilit(?:y|ies)|disclaimers?|indemni\w+|this section|these terms|cannot guarantee|"
                   r"not guarantee|no representation|without notice|certified mail)\b", re.I)
REVIEWS_RE = re.compile(r"\b\d[\d,.]*\s*k?\+?\s*(?:reviews?|ratings?)\b|\b[0-5][.,]\d\s*(?:out of 5|/\s?5|stars?)", re.I)
WAITLIST = re.compile(r"waitlist|invit(?:e|ation)|request access", re.I)
ARTICLE = re.compile(r"/(?:docs?|blog|guides?|changelog|news|help|support|academy|learn|articles?|careers|legal)(?:/|$)", re.I)
RIVALS = re.compile(r"/(?:compare|comparisons?|alternatives?|vs|versus|answers|reviews?)(?:/|$)|-vs-|-alternatives?(?:/|$|\.)", re.I)
BUY_BUTTON = re.compile(r"\badd to (?:cart|bag|basket)\b|\bbuy now\b", re.I)

LINK_KINDS = [  # first match wins; tested against link text, then path
    ("checkout", re.compile(r"\b(?:cart|checkout|basket)\b", re.I)),
    ("pricing", re.compile(r"\bpricing\b|\bplans?(?: (?:and|&) pricing)?\b|\bprices\b", re.I)),
    ("signup", re.compile(r"\bsign[- ]?up\b|\bget started\b|\bstart (?:for )?free|\bstart (?:a |your )?(?:free )?trial\b|"
                          r"\btry (?:it )?(?:for )?free\b|\bcreate (?:an )?account\b|\bregister\b|\bjoin (?:the )?waitlist\b|\brequest (?:an? )?(?:invite|access)\b", re.I)),
    ("sales", re.compile(r"\bbook (?:a )?(?:demo|call|meeting)\b|\b(?:get|request|schedule|see) (?:a )?demo\b|\bcontact sales\b|\btalk to (?:sales|us|an expert)\b|\bcal\.com\b|\bcalendly\b", re.I)),
    ("product", re.compile(r"/products?/[^/]+|/shop/[^/]+|/p/[^/]+|/item/", re.I)),
    ("shop", re.compile(r"\bshop\b|\bstore\b|\bcollections?\b|\bcatalog(?:ue)?\b", re.I)),
    ("docs", re.compile(r"\bdocs?\b|\bdocumentation\b|\bapi\b|\bdevelopers?\b|\bmcp\b", re.I)),
    ("returns", re.compile(r"\breturns?\b|\brefunds?\b|\bshipping\b", re.I)),
    ("faq", re.compile(r"\bfaqs?\b|\bhelp\b", re.I)),
    ("about", re.compile(r"\babout\b|\bcompany\b|\bcontact\b", re.I)),
]
SOCIAL = re.compile(r"^https?://(?:www\.)?(?:x\.com|twitter\.com|linkedin\.com|github\.com|youtube\.com|instagram\.com|"
                    r"tiktok\.com|facebook\.com|crunchbase\.com|g2\.com|trustpilot\.com)/", re.I)
TRUST = {
    "warranty or guarantee": re.compile(r"\bwarrant(?:y|ies)\b|\bguarantees?\b", re.I),
    "returns or refunds": RETURNS_RE,
    "real reviews": REVIEWS_RE,
    "who sells it": re.compile(r"\bauthori[sz]ed (?:dealer|retailer|reseller|seller|partner)|\bofficial (?:store|site|shop|retailer)\b|\bsold by\b|"
                               r"\bwe (?:design|make|build|assemble)\b|\bfamily[- ]owned\b|\bsince (?:19|20)\d\d\b", re.I),
    "security or certification": re.compile(r"\bSOC ?2\b|\bISO ?\d{4,5}\b|\bHIPAA\b|\bPCI\b|\bcertified\b|\blicensed (?:and insured|contractor|professional)|\bfully insured\b", re.I),
}
VAGUE = re.compile(r"\b(?:fast(?:er|est)?|leading|best[- ]in[- ]class|world[- ]class|cutting[- ]edge|seamless(?:ly)?|powerful|"
                   r"revolutionary|next[- ]gen(?:eration)?|state[- ]of[- ]the[- ]art|trusted by|loved by|effortless(?:ly)?|"
                   r"robust|innovative|unmatched|premium quality|high[- ]quality|top[- ]rated|industry[- ]leading|"
                   r"game[- ]chang(?:er|ing)|supercharge|blazing)\b", re.I)


# ---------------------------------------------------------------- fetching

def fetch(url, ua=TOOL_UA, limit=4_000_000, timeout=20):
    """GET one public http(s) page. Never sends cookies or credentials."""
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        return {"status": None, "error": "only http and https URLs are read", "url": url, "body": "", "headers": {}}
    req = urllib.request.Request(url, headers={
        "User-Agent": ua, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, status, final, hdrs = r.read(limit), r.status, r.geturl(), r.headers
    except urllib.error.HTTPError as e:
        try:
            raw = e.read(limit)
        except Exception:
            raw = b""
        status, final, hdrs = e.code, url, e.headers
    except Exception as e:  # DNS, TLS, timeout, proxy refusal
        return {"status": None, "error": f"{type(e).__name__}: {e}"[:160], "url": url, "body": "", "headers": {}}
    enc = (hdrs.get("Content-Encoding") or "").lower()
    try:
        if "gzip" in enc:
            raw = zlib.decompressobj(31).decompress(raw)
        elif "deflate" in enc:
            raw = zlib.decompress(raw)
    except Exception:
        pass
    m = re.search(r"charset=([\w-]+)", hdrs.get("Content-Type") or "")
    try:
        body = raw.decode(m.group(1) if m else "utf-8", errors="replace")
    except LookupError:
        body = raw.decode("utf-8", errors="replace")
    return {"status": status, "error": None, "url": final, "body": body,
            "headers": {k.lower(): v for k, v in hdrs.items()}}


# ---------------------------------------------------------------- robots.txt (RFC 9309)

def parse_robots(text):
    """Return a list of (agents, rules) groups; rules are (allow, pattern, line number)."""
    groups, agents, rules, seen_rule = [], [], [], False
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if seen_rule:
                groups.append((agents, rules))
                agents, rules, seen_rule = [], [], False
            agents.append(val.lower())
        elif key in ("allow", "disallow") and agents:
            seen_rule = True
            if val:  # an empty Disallow blocks nothing
                rules.append((key == "allow", val, n))
    if agents:
        groups.append((agents, rules))
    return groups


def rules_for(groups, bot):
    """Rules for a bot: its own groups merged, or the * groups when it has none."""
    own = [r for a, rs in groups if bot.lower() in a for r in rs]
    if any(bot.lower() in a for a, _ in groups):
        return own, True
    return [r for a, rs in groups if "*" in a for r in rs], False


def robots_allows(groups, bot, url):
    """(allowed, deciding line). The longest matching pattern wins; Allow wins a tie."""
    parts = urllib.parse.urlsplit(url)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    if path == "/robots.txt":
        return True, None
    best = None
    for allow, pat, n in rules_for(groups, bot)[0]:
        end = pat.endswith("$")
        rx = "".join(".*" if c == "*" else re.escape(c) for c in (pat[:-1] if end else pat))
        if re.match(rx + ("$" if end else ""), path):
            rank = (len(pat), allow)
            if best is None or rank > best[0]:
                best = (rank, allow, n)
    return (True, None) if best is None else (best[1], best[2])


def robots_fix(groups, blocked_bots, key_urls):
    """Lines that let the search bots in and keep the site's other private paths private."""
    keep = []
    for allow, pat, _ in rules_for(groups, "*")[0]:
        hits_key = any(not robots_allows([(["*"], [(False, pat, 0)])], "x", u)[0] for u in key_urls)
        if not (hits_key and not allow):
            line = f"{'Allow' if allow else 'Disallow'}: {pat}"
            if line not in keep:
                keep.append(line)
    out = ["# Paste this into your robots.txt. It lets AI search bots read your site.",
           "# Delete any older group for the same bots. Training bots are not touched: that's your call."]
    out += [f"User-agent: {b}" for b in blocked_bots]
    return "\n".join(out + ["Allow: /"] + [k for k in keep if k != "Allow: /"]) + "\n"


# ---------------------------------------------------------------- page parsing

class Page(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "kbd"}
    BLOCK = {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "section", "article", "td", "button", "a", "label",
             "header", "footer", "nav", "main", "ul", "ol", "table", "blockquote", "option"}

    def __init__(self, url, body):
        super().__init__(convert_charrefs=True)
        self.url, self.body = url, body
        self.parts, self.ld_raw, self.meta, self.links, self.headings = [], [], {}, [], []
        self.buttons = []
        self.fields, self.labels_for, self.title, self.canonical = [], set(), "", None
        self._skip = self._label = 0
        self._ld = self._title = self._a = self._h = self._b = None
        try:
            self.feed(body)
            self.close()
        except Exception:
            pass
        self.text = re.sub(r"[ \t\r\f\v\xa0]+", " ", "".join(self.parts))
        self.words = len(re.findall(r"\w+", self.text))
        self.scripted = bool(re.search(r"<script(?![^>]*ld\+json)", body, re.I))
        self.ld = {}
        self.ld_errors = 0
        for b in self.ld_raw:
            try:
                walk(json.loads(b.strip()), self.ld)
            except Exception:
                self.ld_errors += 1

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "script" and a.get("type", "").lower().strip() == "application/ld+json":
            self._ld = []
        elif tag == "title" and not self.title and not self._skip:
            self._title = []
        elif tag == "meta":
            key = a.get("property") or a.get("name") or a.get("itemprop")
            if key and a.get("content"):
                self.meta.setdefault(key.lower(), a["content"])
        elif tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href")
        if tag in self.SKIP:
            self._skip += 1
        if tag in self.BLOCK:
            self.parts.append("\n")
        if tag == "a" and a.get("href"):
            self._a = [a["href"], a.get("aria-label", "")]
        elif tag in ("h1", "h2", "h3"):
            self._h = [tag, ""]
        elif tag == "button":
            self._b = a.get("aria-label", "")
        elif tag == "label":
            self._label += 1
            if a.get("for"):
                self.labels_for.add(a["for"])
        elif tag in ("input", "select", "textarea") and a.get("type", "text").lower() not in ("hidden", "submit", "button", "image", "reset") \
                and "hidden" not in a and a.get("aria-hidden") != "true" and not re.search(r"display:\s*none", a.get("style", ""), re.I):
            named = bool(self._label or a.get("aria-label") or a.get("aria-labelledby") or a.get("title"))
            self.fields.append({"id": a.get("id"), "name": a.get("name") or a.get("id") or a.get("placeholder") or "unnamed",
                                "type": a.get("type", tag), "named": named, "hint": bool(a.get("placeholder"))})

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)

    def handle_endtag(self, tag):
        if tag == "script" and self._ld is not None:
            self.ld_raw.append("".join(self._ld))
            self._ld = None
        elif tag == "title" and self._title is not None:
            self.title, self._title = clean("".join(self._title)), None
        elif tag == "a" and self._a:
            self.links.append((self._a[0], clean(self._a[1])))
            self._a = None
        elif tag == "button" and self._b is not None:
            self.buttons.append(clean(self._b))
            self._b = None
        elif tag in ("h1", "h2", "h3") and self._h:
            self.headings.append((self._h[0], clean(self._h[1])))
            self._h = None
        elif tag == "label":
            self._label = max(0, self._label - 1)
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)
        elif self._title is not None:
            self._title.append(data)
        elif not self._skip:
            self.parts.append(data)
            if self._a:
                self._a[1] += data
            if self._h:
                self._h[1] += data
            if self._b is not None:
                self._b += data

    def unlabelled(self):
        return [f["name"] for f in self.fields if not f["named"] and f["id"] not in self.labels_for]

    def hidden_from_search(self):
        rules = " ".join(self.meta.get(k, "") for k in ("robots", "googlebot", "bingbot")).lower()
        return [w for w in ("noindex", "nosnippet") if w in rules]


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def walk(node, out):
    if isinstance(node, list):
        for n in node:
            walk(n, out)
    elif isinstance(node, dict):
        types = node.get("@type")
        for t in types if isinstance(types, list) else [types]:
            if isinstance(t, str):
                out.setdefault(t.rsplit("/", 1)[-1], []).append(node)
        for v in node.values():
            if isinstance(v, (dict, list)):
                walk(v, out)


def snippet(text, m, width=50):
    end = text.find("\n", m.end())
    s, e = max(0, m.start() - width), min(len(text), m.end() + width, end if end >= 0 else len(text))
    cut = max(text.rfind(x, s, m.start()) for x in ("\n", ". ", "! ", "? "))  # start at a sentence when one is near
    out = clean(text[cut + 1 if cut >= 0 else s:e])
    if s > 0 and cut < 0 and " " in out:
        out = out.split(" ", 1)[1]
    if e < len(text) and text[e] != "\n" and " " in out:
        out = out.rsplit(" ", 1)[0]
        stop = out.rfind(". ")  # and end at one
        if stop >= len(clean(m.group(0))):
            out = out[:stop + 1]
    return out


def offer_facts(page):
    offers = page.ld.get("Offer", []) + page.ld.get("AggregateOffer", [])
    f = {"types": sorted(page.ld), "prices": [], "currency": None, "availability": None, "rating": None, "reviews": None,
         "returns": bool(page.ld.get("MerchantReturnPolicy"))}
    for o in offers:
        p = o.get("price", o.get("lowPrice"))
        if p is None and isinstance(o.get("priceSpecification"), dict):
            p = o["priceSpecification"].get("price")
        if p not in (None, "") and str(p) not in f["prices"]:
            f["prices"].append(str(p))
        f["currency"] = f["currency"] or o.get("priceCurrency")
        f["availability"] = f["availability"] or (str(o.get("availability") or "").rsplit("/", 1)[-1] or None)
        f["returns"] = f["returns"] or bool(o.get("hasMerchantReturnPolicy"))
    for r in page.ld.get("AggregateRating", [])[:1]:
        f["rating"], f["reviews"] = r.get("ratingValue"), r.get("reviewCount") or r.get("ratingCount")
    return f


def price_in_text(text, price):
    try:
        val = float(str(price).replace(",", ""))
    except ValueError:
        return False
    forms = {f"{val:,.2f}", f"{val:.2f}", f"{val:.2f}".replace(".", ",")} | ({f"{val:,.0f}", f"{val:.0f}"} if val == int(val) else set())
    if val == 0:
        return bool(re.search(r"\bfree\b|[$€£]\s?0\b", text, re.I))
    return any(re.search(rf"(?<![\d.,]){re.escape(x)}(?!\d)", text) for x in forms)


# ---------------------------------------------------------------- finding the pages that matter

def same_site(url, host):
    h = (urllib.parse.urlsplit(url).hostname or "").lower()
    base = host.lower().removeprefix("www.")
    return h == base or h.endswith("." + base)


def tidy(url):
    """Drop the fragment and tracking tags. Many shops block tracked addresses in robots.txt."""
    p = urllib.parse.urlsplit(url)
    keep = [kv for kv in p.query.split("&") if kv and not TRACKING.match(kv.split("=")[0])]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "&".join(keep), ""))


def pick(kind, links):
    """The best link of a kind: a normal product before a gift card, a returns page before a shipping one."""
    if kind == "product":
        return next((l for l in links if not GIFT.search(l["url"] + " " + l["text"])), links[0])
    if kind == "returns":
        return next((l for l in links if re.search(r"return|refund", l["url"] + " " + l["text"], re.I)), links[0])
    return links[0]


def classify_links(page, host):
    found = {}
    for href, text in page.links + [("#", b) for b in page.buttons if b]:
        if href.startswith("#") and not WAITLIST.search(text) and not LINK_KINDS[2][1].search(text):
            continue
        if href.startswith(("javascript:", "tel:", "mailto:")):
            continue
        try:
            url = tidy(urllib.parse.urljoin(page.url, href))
            path = urllib.parse.urlsplit(url).path
        except ValueError:
            continue
        article = bool(ARTICLE.search(path))
        for probe in (text[:60], re.sub(r"[-_]", " ", path) if path != "/" else "", url):
            kind = next((k for k, rx in LINK_KINDS if probe and rx.search(probe) and (k != "product" or probe == url)), None)
            if kind:
                break
        if kind in ("returns", "faq", "about"):  # "Free shipping" often links to a collection
            kind = "product" if re.search(r"/products?/[^/]", path) else "shop" if re.search(r"/collections?/", path) else kind
        if article and kind != "docs":
            continue
        if kind and (same_site(url, host) or kind in ("sales", "signup")):
            found.setdefault(kind, []).append({"url": url, "text": text[:60]})
    for node in page.ld.get("ItemList", []):  # collection pages often list their products only here
        for it in node.get("itemListElement") or []:
            u = it.get("url") or (it["item"].get("url") if isinstance(it.get("item"), dict) else None) if isinstance(it, dict) else None
            if isinstance(u, str) and same_site(urllib.parse.urljoin(page.url, u), host) and "shop" in found:
                found.setdefault("product", []).append({"url": tidy(urllib.parse.urljoin(page.url, u)), "text": str(it.get("name") or "")[:60]})
    return found


def audit(site, extra=(), probe=True, pause=0.5, log=lambda s: None):
    start = site if re.match(r"https?://", site) else "https://" + site
    requests = [0]

    def get(url, ua=TOOL_UA):
        if requests[0]:
            time.sleep(pause)
        requests[0] += 1
        log(f"reading {url}" + ("" if ua == TOOL_UA else f" as {ua.split('compatible; ')[-1].split('/')[0]}"))
        r = fetch(url, ua)
        if r["status"] in (403, 429, 503):  # shops that slow down unknown bots often answer the second time
            time.sleep(8 * pause)
            requests[0] += 1
            again = fetch(url, ua)
            r = again if again["status"] and again["status"] < 400 else r
        return r

    home = get(start)
    root = urllib.parse.urlsplit(home["url"] or start)
    base, host = f"{root.scheme}://{root.netloc}", root.hostname or ""
    out = {"tool": f"agentic-seo {VERSION}", "site": host.removeprefix("www."), "url": home["url"],
           "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"), "pages": [], "points": {}, "notes": []}
    if home["status"] is None:
        out["error"] = home["error"]
        return out, {}
    rb = get(base + "/robots.txt")
    is_txt = rb["status"] == 200 and not rb["body"].lstrip()[:1] == "<"
    groups = parse_robots(rb["body"]) if is_txt else []
    robots_unknown = rb["status"] is None or rb["status"] >= 500 or rb["status"] in (401, 403, 429)

    refused = home["status"] >= 400 or (CHALLENGE.search(home["body"][:20000]) and len(home["body"]) < 60000)
    pages, links, seen = {}, {}, set()
    if not refused:
        pages["home"] = Page(home["url"], home["body"])
        if re.fullmatch(r"localhost|[\d.]+|.*\.local|::1", host):
            out["site"] = (pages["home"].meta.get("og:site_name") or re.split(r"\s[|\-–—·:]\s", pages["home"].title)[0] or host) + " (local copy)"
        links = classify_links(pages["home"], host)
        wanted = [("page", u) for u in extra]
        for kind in ("pricing" if "pricing" in links else "faq", "product", "shop", "signup", "checkout", "returns"):
            c = [l for l in links.get(kind, []) if same_site(l["url"], host) and l["url"].rstrip("/") != home["url"].rstrip("/")]
            if c and not (kind == "product" and GIFT.search(pick(kind, c)["url"]) and "shop" in links):  # a shop page may have a real one
                wanted.append((kind, pick(kind, c)["url"]))
        queue, seen = wanted[:6 + len(extra)], {home["url"].rstrip("/")}
        while queue:
            kind, u = queue.pop(0)
            if u.rstrip("/") in seen or len(pages) > 6 + len(extra):
                continue
            seen.add(u.rstrip("/"))
            if not robots_allows(groups, "agentic-seo-audit", u)[0]:
                out["notes"].append(f"Skipped {u}: robots.txt asks tools to stay out.")
                continue
            r = get(u)
            if r["status"] and r["status"] < 400:
                key = kind if kind not in pages else f"{kind} {len(pages)}"
                pages[key] = Page(r["url"], r["body"])
                more = classify_links(pages[key], host)
                for k, v in more.items():
                    links.setdefault(k, []).extend(v)
                if "product" not in pages and "product" not in [k for k, _ in queue] and more.get("product"):
                    queue.append(("product", pick("product", more["product"])["url"]))
            else:
                out["notes"].append(f"{u} answered {r['status'] or r['error']}.")
    extra_pages = {}  # help and policy pages, read only to see if the facts agree
    for kind in ("faq", "returns", "about"):
        for l in links.get(kind, []):
            u = l["url"].rstrip("/")
            if u in seen or len(extra_pages) >= 5 or not same_site(u, host) or not robots_allows(groups, "agentic-seo-audit", u)[0]:
                continue
            seen.add(u)
            r = get(l["url"])
            if r["status"] and r["status"] < 400:
                extra_pages[u] = Page(r["url"], r["body"])
    out["disagree"] = disagreements({**pages, **extra_pages})
    out["headings"] = {urllib.parse.urlsplit(p.url).path or "/": [t for tag, t in p.headings if tag in ("h2", "h3") and t][:20] for p in pages.values()}
    for kind, p in pages.items():
        f = offer_facts(p)
        out["pages"].append({"kind": kind, "url": p.url, "title": p.title, "words_without_javascript": p.words,
                             "structured_data": f["types"], "hidden_from_search": p.hidden_from_search()})
    kinds = set(links)
    has_product = any("Product" in p.ld or "ProductGroup" in p.ld for p in pages.values())
    bag = any(BUY_BUTTON.search(p.text) for p in pages.values())
    software = bool(kinds & {"docs", "signup"}) or any("SoftwareApplication" in p.ld or "WebApplication" in p.ld for p in pages.values())
    shop = bag or "product" in kinds or ("checkout" in kinds and "docs" not in kinds)
    out["business_type"] = "shop" if shop and not ("docs" in kinds and not bag) else "software" if software else "service"
    if has_product and out["business_type"] == "service":
        out["business_type"] = "shop"

    probes = {}
    if probe and not refused:
        for bot, ua in PROBE_UAS.items():
            r = get(home["url"], ua)
            bad = r["status"] is None or r["status"] >= 400 or (CHALLENGE.search(r["body"][:20000]) and len(r["body"]) < 60000)
            thin = not bad and len(r["body"]) < 0.2 * len(home["body"])
            probes[bot] = {"status": r["status"], "result": "refused" if bad else "reduced page" if thin else "ok"}

    out["points"][1] = point_in(pages, groups, rb, robots_unknown, refused, home, probes)
    out["points"][3] = point_proof(pages)
    out["points"][5] = point_facts(pages, out["business_type"])
    out["points"][6] = point_buy(pages, links, out["business_type"], host)
    todo = {2: "Not checked yet. Ask your agent to write 5 questions your buyers ask, then find the page that answers each one.",
            4: "Not checked yet. Ask your agent to search those questions and see which lists name you.",
            7: "Not checked yet. Ask your agent to run each question 3 times in new chats, then walk to your payment page."}
    for n, t in todo.items():
        out["points"][n] = {"status": "check", "evidence": [], "problems": [], "todo": t}
    out["points"] = {str(k): out["points"][k] for k in sorted(out["points"])}
    out["links"] = {k: v[:3] for k, v in links.items()}
    site_pages = {}
    for p in pages.values():
        for href, text in p.links:
            try:
                u = urllib.parse.urljoin(p.url, href).split("#")[0]
            except ValueError:
                continue
            if text and u.startswith("http") and same_site(u, host):
                site_pages.setdefault(u, text[:70])
    out["site_pages"] = dict(list(site_pages.items())[:120])
    out["requests"] = requests[0]
    return out, build_fixes(out, pages, groups, rb)


FACTS = {
    "Returns": re.compile(r"\b(\d{1,3})[- ]days? (?:free )?(?:returns?|refund|money[- ]back|to return)|\breturns? (?:(?:are )?accepted )?(?:within|for|in) (\d{1,3}) days?\b|"
                          r"\b(?:within|have) (\d{1,3}) days (?:to return|for a refund|of delivery)", re.I),
    "Warranty": re.compile(r"\b(\d{1,2})[- ](?:years?) (?:limited )?(?:warranty|guarantee)\b|\b(?:warranty|guarantee) (?:of|for|is|lasts) (\d{1,2}) years?\b", re.I),
    "Free trial": re.compile(r"\b(\d{1,3})[- ]day (?:free )?trial\b", re.I),
    "Free shipping over": re.compile(r"\bfree (?:\w+ )?shipping (?:on (?:all )?orders )?(?:over|above|from) ([$€£]\s?\d+)", re.I),
}
UNIT = {"Returns": " days", "Warranty": " years", "Free trial": " days", "Free shipping over": ""}


def disagreements(pages):
    """The same fact with a different number on two pages. One page can list several (sale items, holidays), so only pages with nothing in common count."""
    out = []
    for fact, rx in FACTS.items():
        said = []
        for p in pages.values():
            values = {next(g for g in m.groups() if g) for m in rx.finditer(p.text)}
            if values and p.url not in [u for u, _ in said]:
                said.append((p.url, values))
        if any(not a & b for _, a in said for _, b in said):
            out.append({"fact": fact, "says": [{"value": " or ".join(sorted(v)) + UNIT[fact], "page": urllib.parse.urlsplit(u).path or "/"} for u, v in said]})
    return out


# ---------------------------------------------------------------- the points a script can judge

def verdict(problems, checks, evidence, **more):
    return {"status": "fix" if problems else "check" if checks else "pass", "problems": problems, "to_confirm": checks,
            "evidence": evidence, **more}


def point_in(pages, groups, rb, robots_unknown, refused, home, probes):
    problems, checks, ev = [], [], []
    if refused:
        checks.append(f"Your site turned away a plain visit ({home['status']}). Your firewall may be doing the same to AI. "
                      "Check its bot settings, then run this again.")
    urls = [p.url for p in pages.values()] or [home["url"]]
    blocked = {}
    for bot in SEARCH_BOTS:
        for u in urls:
            ok, line = robots_allows(groups, bot, u)
            if not ok:
                blocked.setdefault(bot, []).append((u, line))
    if robots_unknown:
        checks.append(f"Your robots.txt answered {rb['status'] or rb['error']}. Some crawlers read that as \"stay out\".")
    elif blocked:
        whole = {b: hits for b, hits in blocked.items() if len(hits) == len(urls)}
        same = {}  # one sentence per rule, not per bot
        for bot, hits in blocked.items():
            where = "every page we read" if bot in whole else ", ".join(urllib.parse.urlsplit(u).path or "/" for u, _ in hits)
            same.setdefault((hits[0][1], where), []).append(f"{SEARCH_BOTS[bot]} ({bot})")
        for (line, where), bots in same.items():
            problems.append(f"Line {line} of your robots.txt blocks {', '.join(bots)} on {where}.")
    else:
        ev.append("Your robots.txt lets in all 8 AI bots we check." if rb["status"] == 200 else "You have no robots.txt, so it blocks nobody.")
    training = [b for b in TRAINING_BOTS if not robots_allows(groups, b, urls[0])[0]]
    if training:
        ev.append(f"You block these training bots: {', '.join(training)}. That's your call. It doesn't hide you from AI search."
                  + (" Except Google-Extended: Gemini also needs it to use your site in an answer." if "Google-Extended" in training else ""))
    bad = [b for b, r in probes.items() if r["result"] == "refused"]
    if bad:
        checks.append(f"Your server lets a normal visitor in but turns away {', '.join(bad)}. That's usually a firewall rule. "
                      "We only copied the bot's name, so check your firewall log before you change anything.")
    elif probes:
        ev.append(f"Your server let in visits named {', '.join(probes)}.")
    elif not refused:
        checks.append("We didn't test your firewall. If it's your site, run this again without --no-bot-check.")
    for kind, p in pages.items():
        if p.words < 100 and p.scripted and kind not in ("signup", "checkout"):
            problems.append(f"{page_name(kind, p)} has only {p.words} words before JavaScript runs. Many AI crawlers see it almost empty.")
        if p.hidden_from_search():
            (ev if kind in ("signup", "checkout") else checks if kind == "returns" else problems).append(f"{page_name(kind, p)} is marked {' and '.join(p.hidden_from_search())}, so it tells search engines not to use it.")
    if pages and not any(p.words < 100 for k, p in pages.items() if k not in ("signup", "checkout")):
        ev.append(f"Your text is there before JavaScript runs ({pages['home'].words:,} words on the home page).")
    return verdict(problems, checks, ev, blocked_bots=list(blocked), probes=probes)


def line_of(text, m):
    s, e = text.rfind("\n", 0, m.start()) + 1, text.find("\n", m.end())
    return text[s:e if e >= 0 else len(text)]


def own_price(page):
    """The price of what the page sells: the structured one when it is visible, else the first after the title that is no promo."""
    ms = [m for m in PRICE_RE.finditer(page.text)
          if not PROMO_BEFORE.search(page.text[max(0, m.start() - 30):m.start()]) and not PROMO_AFTER.match(page.text[m.end():m.end() + 12])]
    known = offer_facts(page)["prices"]
    h1 = next((t for tag, t in page.headings if tag == "h1" and t), None)
    at = page.text.find(h1) if h1 else -1
    return (next((m for m in ms if any(price_in_text(m.group(0), x) for x in known)), None)
            or next((m for m in ms if m.start() > at >= 0), None) or (ms[0] if ms else None))


def page_name(kind, p):
    return "Your home page" if kind == "home" else urllib.parse.urlsplit(p.url).path or "/"


def sentences(text):
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        s = clean(s)
        if 4 <= len(s.split()) <= 45:
            yield s


def point_proof(pages):
    vague, proof, seen = [], [], set()
    for kind, p in pages.items():
        if kind in ("signup", "checkout", "returns"):
            continue
        for s in sentences(p.text):
            if s in seen:
                continue
            seen.add(s)
            number = re.search(r"\d", re.sub(r"\b(?:19|20)\d\d\b", "", s))
            if number and not PRICE_RE.search(s):
                proof.append({"page": kind, "text": s})
            elif VAGUE.search(s) and not number:
                vague.append({"page": kind, "text": s, "word": VAGUE.search(s).group(0)})
    trust = {}
    for name, rx in TRUST.items():
        hit = next(((p, m) for p in pages.values() for m in rx.finditer(p.text) if not LEGAL.search(line_of(p.text, m))), None)
        trust[name] = snippet(hit[0].text, hit[1]) if hit else None
    orgs = [o for p in pages.values() for t in ("Organization", "Corporation", "LocalBusiness", "OnlineStore", "Store") for o in p.ld.get(t, [])]
    if not trust["who sells it"] and orgs and (orgs[0].get("legalName") or orgs[0].get("address")):
        trust["who sells it"] = f"In structured data: {orgs[0].get('legalName') or orgs[0].get('name')}"
    have = [k for k, v in trust.items() if v]
    return {"status": "check", "problems": [],
            "evidence": [f"Reasons to trust you: {', '.join(have) or 'none found'}. {len(proof)} lines with a number, {len(vague)} vague claims with nothing behind them."],
            "trust_facts": trust,
            "vague_claims": vague[:15], "sentences_with_numbers": proof[:15],
            "todo": "Read both lists. Fix when the main claims have no proof next to them, or the trust facts that fit this business are missing."}


def point_facts(pages, kind):
    problems, checks, ev, nice = [], [], [], []
    if not pages:
        return verdict([], ["We couldn't read any page."], [])
    order = [k for k in pages if k.startswith("product")] + [k for k in pages if k.startswith("page")] + [k for k in pages if k in ("pricing", "faq")] + ["home"]
    # A price on a comparison page or an article is usually someone else's.
    main = [p for p in (pages[k] for k in dict.fromkeys(order) if k in pages)
            if p is pages.get("home") or not (RIVALS.search(p.url) or ARTICLE.search(urllib.parse.urlsplit(p.url).path))]
    facts = [(p, offer_facts(p)) for p in main]
    priced = next(((p, own_price(p)) for p in main if own_price(p)), None)
    structured = next(((p, f) for p, f in facts if f["prices"]), None)
    path = lambda p: "your home page" if p is pages.get("home") else urllib.parse.urlsplit(p.url).path
    if priced and kind == "shop" and pages.get("product") not in (None, priced[0]) and not own_price(pages["product"]):
        problems.append(f"No price in the text of {path(pages['product'])}. The one an agent can read is {clean(own_price(priced[0]).group(0)) if hasattr(own_price(priced[0]), 'group') else own_price(priced[0])} on {path(priced[0])}.")
    elif priced:
        ev.append(f"Your price is in plain text on {path(priced[0])}: \"{snippet(priced[0].text, priced[1])}\"")
    else:
        problems.append("No price in the text an agent can read." + (" It's only in your structured data, and AI assistants often skip that." if structured else ""))
    if structured:
        p, f = structured
        ev.append(f"Your structured data on {path(p)} says {', '.join(f['prices'][:4])} {f['currency'] or ''}.".replace(" .", "."))
        if len(f["prices"]) <= 3 and not any(price_in_text(p.text, x) for x in f["prices"]):
            problems.append(f"Your structured data says {f['prices'][0]}, but {path(p)} doesn't show it. An agent can read two different prices.")
    else:
        nice.append("No price in your structured data. That's fine, the text on the page is what counts.")
    if not any(t in p.ld for p in pages.values() for t in ("Organization", "Corporation", "LocalBusiness", "OnlineStore", "Store")):
        nice.append("Structured data that says who runs the site.")
    if kind == "shop":
        best = facts[0]
        if not STOCK_RE.search(best[0].text):  # a buy button plus structured stock is enough to go on
            (nice if best[1]["availability"] and BUY_BUTTON.search(best[0].text) else problems).append(f"{path(best[0])} doesn't say if it's in stock.")
        terms = RETURNS_RE.search(best[0].text)
        if terms:
            ev.append(f"Your returns are on {path(best[0])} too: \"{clean(terms.group(0))}\".")
        elif re.search(r"\bfinal sale\b", best[0].text, re.I):
            ev.append(f"{path(best[0])} says it's a final sale.")
        else:
            where = next((path(p) for k, p in pages.items() if p is not best[0] and RETURNS_RE.search(p.text)), None)
            problems.append(f"Your return terms are on {where}, not next to the price on {path(best[0])}." if where else
                            f"{path(best[0])} links to your return policy but doesn't say how many days." if RETURNS_LINK.search(best[0].text) else
                            f"{path(best[0])} doesn't show your return policy.")
        if not re.search(r"\bwarrant(?:y|ies)\b|\bguarantee", best[0].text, re.I):
            nice.append("No warranty on the page.")
        if not (best[1]["rating"] or REVIEWS_RE.search(best[0].text)):
            nice.append("No rating or review count. Add one only if the reviews are real.")
    if kind == "software" and not any(re.search(r"\bcancel|\brefund", p.text, re.I) for p in main):
        nice.append("Nothing about canceling or refunds on the pages we read.")
    errs = sum(p.ld_errors for p in pages.values())
    if errs:
        problems.append(f"{errs} structured data block{'s are' if errs > 1 else ' is'} broken, so nobody can read {'them' if errs > 1 else 'it'}.")
    problems, ev, nice = ([s[0].upper() + s[1:] for s in group] for group in (problems, ev, nice))
    return verdict(problems, checks, ev, nice_to_have=nice, todo="Also read the page: is it clear who it is best for, what is included and what the limits are?")


def point_buy(pages, links, kind, host):
    problems, checks, ev = [], [], []
    if not pages:
        return verdict([], ["We couldn't read any page."], [])
    door = pages.get("checkout") if kind == "shop" else pages.get("signup")
    buy_word = next((BUY_BUTTON.search(p.text).group(0) for p in pages.values() if BUY_BUTTON.search(p.text)), None)
    starts = links.get("signup", [])
    waitlist = bool(starts) and all(WAITLIST.search(l["text"]) for l in starts)
    if kind == "shop":
        if buy_word:
            ev.append(f"Your \"{buy_word}\" button is in the text an agent reads.")
        else:
            problems.append("No \"add to cart\" or \"buy now\" in the text an agent can read.")
    elif waitlist:
        problems.append(f"The way in is \"{starts[0]['text']}\", so an agent can't finish today.")
    elif starts:
        ev.append(f"Buyers can start on their own: \"{starts[0]['text'] or 'link'}\" goes to {starts[0]['url']}")
    elif links.get("sales"):
        problems.append(f"The only way to start is \"{links['sales'][0]['text'] or 'book a call'}\". An agent can't take a sales call.")
    else:
        checks.append("We found no sign-up, cart or booking link. Check how a customer pays you.")
    if door:
        path = urllib.parse.urlsplit(door.url).path or "/"
        if CAPTCHA.search(door.body):
            checks.append(f"{path} loads a captcha. Make sure a normal visitor never sees it.")
        if kind == "shop" and re.search(r"/(?:login|signin|sign-in|account/login|customer_authentication)\b", path, re.I):
            problems.append(f"Your checkout opens a login page ({path}). Let people buy as a guest.")
        un = door.unlabelled()
        if un:
            problems.append(f"{len(un)} box{'es' if len(un) > 1 else ''} on {path} {'have' if len(un) > 1 else 'has'} no label: {', '.join(un[:5])}. An agent has to guess what goes where.")
        elif door.fields:
            ev.append(f"Every box on {path} has a label.")
        elif door.words < 60:
            checks.append(f"{path} is almost empty before JavaScript runs. Open it in a browser and check every box has a label.")
    elif kind != "service" and not waitlist:
        checks.append(f"The {'checkout' if kind == 'shop' else 'sign-up'} page wasn't read. Open it in a browser and walk to the payment step.")
    return verdict(problems, checks, ev)


# ---------------------------------------------------------------- fixes the script can write

def build_fixes(out, pages, groups, rb):
    fixes = {}
    p1 = out["points"].get("1", {})
    if p1.get("blocked_bots"):
        fixes["robots.txt"] = robots_fix(groups, p1["blocked_bots"], [p.url for p in pages.values()])
    home = pages.get("home")
    if not home:
        return fixes
    known = {t for p in pages.values() for t in p.ld}
    blocks, missing = [], []
    name = home.meta.get("og:site_name") or re.split(r"\s[|\-–—·:]\s", home.title)[0] or out["site"]
    if not known & {"Organization", "Corporation", "LocalBusiness", "OnlineStore", "Store"}:
        org = {"@context": "https://schema.org", "@type": "OnlineStore" if out["business_type"] == "shop" else "Organization",
               "name": clean(name), "url": home.canonical or home.url}
        if home.meta.get("description") or home.meta.get("og:description"):
            org["description"] = clean(home.meta.get("description") or home.meta["og:description"])
        socials = list(dict.fromkeys(h for h, _ in home.links if SOCIAL.match(h)))[:8]
        if socials:
            org["sameAs"] = socials
        missing.append("Organization: logo (full image URL), contact email or phone")
        blocks.append(org)
    prod = next((pages[k] for k in pages if k.startswith(("product", "page")) and not RIVALS.search(pages[k].url)), None) or pages.get("pricing")
    if prod and not known & {"Offer", "AggregateOffer", "Product", "SoftwareApplication", "WebApplication", "Service"}:
        shop = out["business_type"] == "shop"
        h1 = next((t for tag, t in prod.headings if tag == "h1" and t), None)
        item = {"@context": "https://schema.org",
                "@type": "Product" if shop else "SoftwareApplication" if out["business_type"] == "software" else "Service",
                "name": (h1 or clean(name)) if shop else clean(name), "url": prod.canonical or prod.url}
        d = prod.meta.get("description") or prod.meta.get("og:description")
        if d:
            item["description"] = clean(d)
        if shop and prod.meta.get("og:image"):
            item["image"] = urllib.parse.urljoin(prod.url, prod.meta["og:image"])
        amount = prod.meta.get("product:price:amount") or prod.meta.get("og:price:amount")
        code = prod.meta.get("product:price:currency") or prod.meta.get("og:price:currency")
        if amount and code:
            item["offers"] = {"@type": "Offer", "price": amount, "priceCurrency": code, "url": prod.url}
            missing.append("Offer: availability (InStock or OutOfStock)")
        else:
            seen = list(dict.fromkeys(clean(m.group(0)) for m in PRICE_RE.finditer(prod.text)))[:6]
            missing.append("Offer: price and currency of each plan or product" + (f" (on the page: {', '.join(seen)})" if seen else ""))
        blocks.append(item)
    if blocks:
        note = "\n".join(f"  - {m}" for m in missing)
        body = "\n".join('<script type="application/ld+json">\n' + json.dumps(b, indent=2, ensure_ascii=False).replace("</", "<\\/") + "\n</script>" for b in blocks)
        fixes["structured-data.html"] = ("<!-- Built only from what your site already says. Check it, then paste it into <head>.\n"
                                         f"You still need to add:\n{note}\n"
                                         "Don't add a rating or a price that visitors can't see on the page. -->\n" + body + "\n")
    return fixes


# ---------------------------------------------------------------- report

ANSWER_FILE = re.compile(r"^q(\d+)-(\d+)\.(?:md|txt)$", re.I)
URL_RE = re.compile(r"https?://[^\s<>()\[\]\"'`|]+")
WIDTH = 46


def page_key(url):
    """One key per article, so the www, AMP and UK copies of a page count as one."""
    u = urllib.parse.urlsplit(url.rstrip(".,;:*"))
    host = re.sub(r"^(?:www|amp|m)\.", "", u.netloc.lower())
    return host + re.sub(r"^/(?:us|uk|au|ca)(?=/)", "", u.path).rstrip("/")


def says(text, names):
    return any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text, re.I) for n in names if n)


def read_answers(folder):
    """Read answers/<date>/<assistant>/q<question>-<run>.md. Line 1 is "picks: A; B", the rest is the answer as given."""
    root = os.path.join(folder, "answers")
    if not os.path.isdir(root):
        return None
    try:
        setup = load(os.path.join(folder, "questions.json"), {})
    except ValueError as e:
        sys.exit(f"questions.json is not valid JSON: {e}")
    brand, questions = setup.get("brand", ""), setup.get("questions", [])
    if not brand or not questions:
        sys.exit(f'{folder}/questions.json needs "brand" and "questions".')
    you = [brand] + list(setup.get("also_called", []))
    banned = [str(w) for w in setup.get("category_words", [])]
    own = {i for i, q in enumerate(questions, 1) if banned and not any(re.search(rf"(?<!\w){re.escape(w)}(?:s|es)?(?!\w)", q, re.I) for w in banned)}
    rows, notes = [], []
    for base, _, names in sorted(os.walk(root)):
        where = os.path.relpath(base, root).split(os.sep)
        for name in sorted(names):
            m = ANSWER_FILE.match(name)
            label = "/".join(where + [name])
            if not m or len(where) != 2 or not re.match(r"^\d{4}-\d\d-\d\d$", where[0]):
                notes.append(f"{label}: skipped. Use answers/2026-01-31/chatgpt/q1-1.md.")
                continue
            q = int(m[1])
            if not 1 <= q <= len(questions):
                notes.append(f"{label}: skipped. There is no question {q} in questions.json.")
                continue
            with open(os.path.join(base, name), encoding="utf-8") as f:
                head, _, whole = f.read().partition("\n")
            wrong = re.match(r"\s*wrong:\s*(.+)", whole, re.I)
            if wrong:
                whole = whole[wrong.end():]
            body, searches = split_searches(whole)
            body = URL_RE.sub(" ", body)  # a name inside a link is not a name the reader sees
            if not head.lower().startswith("picks:"):
                notes.append(f'{label}: skipped. Line 1 must be "picks: A; B" or "picks: none".')
                continue
            picks, seen = [], set()
            for pick in (x.strip() for x in head[6:].split(";")):
                if not pick or pick.lower() in ("none", "nobody") or pick.lower() in seen:
                    continue
                if not says(body, you if says(pick, you) else [pick]):
                    notes.append(f'{label}: "{pick}" is not in the answer, so it does not count.')
                    continue
                seen.add(pick.lower())
                picks.append(brand if says(pick, you) else pick)
            rows.append({"date": where[0], "assistant": where[1], "question": q, "picks": picks, "named": says(body, you),
                         "own_words": q in own, "searches": searches, "wrong": wrong[1].strip() if wrong else "",
                         "pages": sorted({page_key(u) for u in URL_RE.findall(whole)})})
    return {"brand": brand, "you": you, "questions": questions, "rows": rows, "notes": notes, "banned": banned,
            "rivals": [str(r) for r in setup.get("rivals", [])], "site": page_key("https://" + re.sub(r"^https?://", "", setup.get("site", ""))) if setup.get("site") else ""} if rows else None


def split_searches(text):
    """The answer itself, and the searches the assistant says it ran ("Searches:" and a list)."""
    m = re.search(r"^\W*searches\W*$", text, re.I | re.M)
    if not m:
        return text, []
    end = re.search(r"^\W*pages used\W*$", text[m.end():], re.I | re.M)
    block = text[m.end():m.end() + end.start()] if end else text[m.end():]
    found = [clean(re.sub(r"^\s*(?:\d+[.)]|[-*])\s*", "", l)) for l in block.splitlines() if l.strip()]
    return text[:m.start()] + (text[m.end() + end.start():] if end else ""), found


def loss(row, ans):
    """What one answer did to you. Named is not picked, and each way to lose has its own fix."""
    if row["wrong"]:
        return "wrong"
    if ans["brand"] in row["picks"]:
        return "picked"
    if row["named"]:
        return "passed over"
    if ans["site"] and any(p == ans["site"] or p.startswith(ans["site"] + "/") for p in row["pages"]):
        return "source only"
    return "rivals" if row["picks"] else "nobody"


LOSSES = {
    "picked": ("Picks you", "Keep these pages up to date"),
    "wrong": ("Says something wrong about you", "Find the old page it read and correct it"),
    "passed over": ("Names you, picks someone else", "Answer its reason on your page"),
    "source only": ("Reads your page, never names you", "Put your name in the first sentence"),
    "nobody": ("Names nobody", "Open ground. Publish the answer first"),
    "rivals": ("Names rivals, not you", "Get on the pages it read"),
}
TOPICS = {"Price": r"price|pricing|cost|cheap|budget|under [$€£]?\d|deal", "Reviews and tests": r"reviews?|tested|rating|reddit|wirecutter",
          "Best of lists": r"\bbest\b|\btop \d", "This year": r"\b20[2-3]\d\b", "Comparisons": r"\bvs\b|versus|alternatives?|compar",
          "Returns and warranty": r"returns?\b|refund|warranty", "How to": r"how to|tips|fix"}


def losses(ans):
    count = collections.Counter(loss(r, ans) for r in latest(ans))
    return [(k, count[k]) for k in LOSSES if count[k]]


def added_names(ans):
    """Names the assistant typed into its own searches that the buyer never said."""
    rows = [r for r in latest(ans) if r["searches"]]
    names = {}
    for n in [ans["brand"]] + ans["rivals"] + [p for r in ans["rows"] for p in r["picks"]]:
        names.setdefault(n.lower(), n)
    count = collections.Counter(n for r in rows for n in names.values()
                                if says(" ".join(r["searches"]), ans["you"] if n == ans["brand"] else [n]) and not says(ans["questions"][r["question"] - 1], [n]))
    return len(rows), count.most_common()


def topics(ans):
    rows = [r for r in latest(ans) if r["searches"]]
    return sorted(((sum(bool(re.search(rx, " ".join(r["searches"]), re.I)) for r in rows), t) for t, rx in TOPICS.items()), reverse=True)


def tracker(ans):
    """For each assistant: how often every name gets picked, date by date, over the questions asked on all those dates."""
    out = []
    for who, own in sorted({(r["assistant"], r["own_words"]) for r in ans["rows"]}):
        mine = [r for r in ans["rows"] if r["assistant"] == who and r["own_words"] == own]
        dates = sorted({r["date"] for r in mine})[-12:]
        shared = set.intersection(*({r["question"] for r in mine if r["date"] == d} for d in dates))
        months, spelling = [], {}
        for d in dates:
            rows = [r for r in mine if r["date"] == d and r["question"] in shared]
            picks = collections.Counter()
            for r in rows:
                for name in r["picks"]:
                    picks[spelling.setdefault(name.lower(), name)] += 1
            months.append({"date": d, "answers": len(rows), "picks": picks, "named": sum(r["named"] for r in rows),
                           "nobody": sum(not r["picks"] for r in rows)})
        rivals = {n for m in months for n in m["picks"]} - {ans["brand"]}
        rivals = sorted(rivals, key=lambda n: (-months[-1]["picks"][n], -sum(m["picks"][n] for m in months), n.lower()))
        out.append({"assistant": who, "own_words": own, "months": months, "rivals": rivals, "shared": sorted(shared)})
    return out


def latest(ans):
    last = max(r["date"] for r in ans["rows"])
    return [r for r in ans["rows"] if r["date"] == last]


def pages_read(ans):
    return collections.Counter(p for r in latest(ans) for p in r["pages"]).most_common()


def first_pick(ans, q):
    """Who the newest answers put first for one question: 'Lume Cube, 3 of 3'."""
    rows = [r for r in latest(ans) if r["question"] == q]
    if not rows:
        return ""
    first = collections.Counter(r["picks"][0] for r in rows if r["picks"])
    if not first:
        return "nobody yet"
    name, n = first.most_common(1)[0]
    return f"{name} first, {n} of {len(rows)}"


def day(date):
    d = datetime.date.fromisoformat(date)
    return f"{d.day} {d:%b}"


def next_month(date):
    d = datetime.date.fromisoformat(date)
    return datetime.date(d.year + d.month // 12, d.month % 12 + 1, min(d.day, 28)).isoformat()


def nice(assistant):
    known = {"chatgpt": "ChatGPT", "claude": "Claude", "perplexity": "Perplexity", "gemini": "Gemini", "copilot": "Copilot"}
    return known.get(assistant.lower(), assistant)


def tracker_title(t, ans):
    who = nice(t["assistant"])
    return f"Who {who} picks when buyers don't say \"{ans['banned'][0]}\"" if t["own_words"] else f"Who {who} picks"


def tracker_table(t, brand, months=12, rivals=5):
    """Header and rows for one assistant, the owner last."""
    shown = t["months"][-months:]
    head = [""] + [day(m["date"]) for m in shown]
    rows = [[n] + [f"{m['picks'][n]} of {m['answers']}" for m in shown] for n in t["rivals"][:rivals]]
    if any(m["nobody"] for m in shown):
        rows.append(["Nobody"] + [f"{m['nobody']} of {m['answers']}" for m in shown])
    return head, rows + [["You"] + [f"{m['picks'][brand]} of {m['answers']}" for m in shown]]


def tracker_csv(ans, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "assistant", "questions", "name", "picked_in", "answers"])
        for t in tracker(ans):
            for m in t["months"]:
                kind = "own words" if t["own_words"] else "category"
                for name in [ans["brand"]] + t["rivals"]:
                    w.writerow([m["date"], t["assistant"], kind, name, m["picks"][name], m["answers"]])
                w.writerow([m["date"], t["assistant"], kind, "(nobody)", m["nobody"], m["answers"]])


def wrap(text, first="", rest=None):
    return textwrap.wrap(str(text), WIDTH, initial_indent=first, subsequent_indent=first if rest is None else rest,
                         break_long_words=False, break_on_hyphens=False) or [first.rstrip()]


def columns(cells, widths):
    """One table row, each cell wrapped inside its own column."""
    parts = [textwrap.wrap(str(c), w - 1, break_long_words=False) or [""] for c, w in zip(cells, widths)]
    return ["".join((p[i] if i < len(p) else "").ljust(w) for p, w in zip(parts, widths)).rstrip()
            for i in range(max(map(len, parts)))]


def picks_text(ans):
    lines = []
    for t in tracker(ans):
        head, rows = tracker_table(t, ans["brand"], months=3)
        widths = [16] + [10] * (len(head) - 1)
        lines += [""] + wrap(tracker_title(t, ans).upper()) + columns(head, widths)
        for r in rows:
            lines += columns(r, widths)
    lines += [f"Ask again on {day(next_month(max(r['date'] for r in ans['rows'])))}."]
    total = len(latest(ans))
    lines += ["", f"WHY YOU LOSE, out of {total} answers"]
    for k, n in losses(ans):
        lines += [f"{n:>2}  {LOSSES[k][0]}"] + wrap(LOSSES[k][1], "    ")
    n, names = added_names(ans)
    if names:
        lines += ["", "NAMES AI TYPED BY ITSELF"] + ["In its own searches. No buyer said them."]
        lines += [f"{name:<16}{c} of {n}" for name, c in names[:5]]
        if not any(name == ans["brand"] for name, _ in names):
            lines += [f"{'You':<16}0 of {n}"]
    if n:
        lines += ["", "WHAT ELSE IT SEARCHED FOR"] + [f"{t:<22}{c} of {n}" for c, t in topics(ans)[:4] if c]
    return lines


def extras(folder, findings, ans, data=None):
    """The rival, page, plan and pitch parts of findings.json, kept only where they hold up."""
    notes, fixes = [], os.path.join(folder, "fixes")
    items = lambda key, need: [x for x in findings.get(key) or [] if isinstance(x, dict) and x.get(need)]
    def ready(item):
        f = item.get("file")
        if f and not os.path.isfile(os.path.join(fixes, f)):
            notes.append(f"fixes/{f} is not there, so it is not shown as ready.")
            f = ""
        return {**item, "file": f or ""}
    rival = findings.get("rival") if isinstance(findings.get("rival"), dict) else {}
    if rival and not (rival.get("name") and rival.get("rows")):
        rival = {}
    if rival and ans and not any(says(p, [rival["name"]]) for r in ans["rows"] for p in r["picks"]):
        notes.append(f"No saved answer picks {rival['name']}, so the comparison is left out.")
        rival = {}
    counts = dict(pages_read(ans)) if ans else {}
    pages = [{**p, "answers": counts.get(page_key(p["url"]), 0)} for p in items("pages", "url")]
    plan, asked = [], ans["questions"] if ans else []
    if not ans:
        try:
            asked = load(os.path.join(folder, "questions.json"), {}).get("questions", [])
        except (ValueError, AttributeError):
            notes.append("questions.json is not valid JSON.")
    for p in items("plan", "question"):
        q, p = p["question"], ready(p)
        if isinstance(q, int):
            if not 1 <= q <= len(asked):
                notes.append(f"plan: there is no question {q} in questions.json.")
                continue
            p["picked"], p["question"] = first_pick(ans, q) if ans else "", asked[q - 1]
        plan.append(p)
    pitches = [ready(p) for p in items("pitches", "to")]
    found = {d["fact"].lower(): d for d in (data or {}).get("disagree", [])}
    for d in items("facts", "fact"):
        if isinstance(d.get("says"), list) and len(d["says"]) > 1:
            found[d["fact"].lower()] = {**found.get(d["fact"].lower(), {}), **d}
        elif d.get("ignore"):
            found.pop(d["fact"].lower(), None)
        elif d["fact"].lower() in found and d.get("use"):
            found[d["fact"].lower()] = {**found[d["fact"].lower()], "use": d["use"]}
    for p in pitches:
        if p["file"]:
            with open(os.path.join(fixes, p["file"]), encoding="utf-8") as f:
                gaps = f.read().count("ASK THE OWNER")
            p["gaps"] = gaps
    return {"rival": rival, "pages": sorted(pages, key=lambda p: -p["answers"]), "plan": plan, "pitches": pitches, "facts": list(found.values()), "notes": notes, "asked": bool(ans),
            "on_lists": [] if ans else collections.Counter(str(n) for p in pages for n in dict.fromkeys(p.get("names") or [])).most_common()}


def names_on(p):
    names = [str(n) for n in p.get("names") or []]
    if p.get("names_you"):
        return "You're on it" + (f", with {', '.join(names[:3])}" if names else "")
    return f"Names {', '.join(names[:3])}, not you" if names else "Names no product" if p.get("names") == [] else "You're not on it"


def extras_text(x):
    lines = []
    if x["facts"]:
        lines += ["", "YOUR PAGES DISAGREE"]
        for d in x["facts"]:
            lines += [d["fact"]]
            for v in d["says"]:
                lines += columns(("", v["value"], v["page"]), (3, 14, 29))
            lines += wrap("Use: " + d["use"], "   ") if d.get("use") else []
    if x["rival"]:
        r, widths = x["rival"], (12, 17, 17)
        lines += ["", (f"WHY AI PICKS {r['name'].upper()}" if x["asked"] else f"{r['name'].upper()} NEXT TO YOU")] + columns(("", r["name"], "You"), widths)
        for row in r["rows"]:
            lines += columns((row.get("what", ""), row.get("them", ""), row.get("you", "")), widths)
        if r.get("against"):
            lines += ["", f"WHAT AI SAYS AGAINST {r['name'].upper()}"]
            for a in r["against"]:
                lines += wrap(a["text"], f"{a['answers']}x  ", "    ")
        lines += [""] + wrap("Your opening: " + r["opening"]) if r.get("opening") else []
    if x["pages"]:
        asked = any(p["answers"] for p in x["pages"])
        if x["on_lists"]:
            n = len(x["pages"])
            lines += ["", "WHO THE LISTS NAME"] + ["From a web search. No AI was asked yet."] + [f"{name:<16}{c} of {n}" for name, c in x["on_lists"][:6]]
            lines += [f"{'You':<16}{sum(bool(p.get('names_you')) for p in x['pages'])} of {n}"]
        lines += ["", "PAGES AI READS, in how many answers" if asked else "PAGES A SEARCH FINDS"]
        for i, p in enumerate(x["pages"][:5], 1):
            lines += wrap(p.get("title") or page_key(p["url"]), f"{p['answers']}x  " if asked else f"{i}   ", "    ") + wrap(names_on(p), "    ")
    if x["plan"]:
        lines += ["", "PAGES TO PUBLISH"]
        for i, p in enumerate(x["plan"], 1):
            lines += wrap(p["question"], f"{i}  ", "   ")
            lines += wrap(f"AI picks {p['picked']}" if p.get("picked") else p.get("why", ""), "   ")
            lines += ["   " + (f"Ready: {p['file']}" if p["file"] else "Next")]
    if x["pitches"]:
        lines += ["", "PITCHES TO SEND"]
        for i, p in enumerate(x["pitches"], 1):
            lines += wrap(p["to"], f"{i}  ", "   ") + (wrap(p["why"], "   ") if p.get("why") else [])
            lines += [f"   Ready: {p['file']}"] if p["file"] else []
    return lines


FREE_DATA = (
    ("Your server log", "The pages ChatGPT, Claude and Perplexity open for a person who is asking right now. Run the script with: log access.log"),
    ("Bing Webmaster Tools, AI Performance", "The searches Copilot ran before it used your pages. Free, and it can import your site from Google."),
    ("Google Search Console, Generative AI report", "Clicks and views from AI Overviews and AI Mode. Small sites may not see it yet."),
    ("Ask every new customer", "\"How did you first hear about us?\" Analytics can't see someone who asked an AI, then typed your address."),
)


def from_answers(ans, x):
    """What the saved answers settle on their own for steps 4 and 7. They can fail a step, never pass it."""
    out = {}
    if ans:
        scored = [r for r in latest(ans) if not r["own_words"]] or latest(ans)
        worst = min(((sum(r["named"] for r in rows), len(rows), who) for who in {r["assistant"] for r in scored}
                     for rows in [[r for r in scored if r["assistant"] == who]]), key=lambda t: t[0] / t[1])
        if worst[0] * 2 < worst[1]:
            out[7] = f"{nice(worst[2])} named you in {worst[0]} of {worst[1]} answers."
    on = sum(bool(p.get("names_you")) for p in x["pages"])
    if len(x["pages"]) > 2 and on < 2:
        out[4] = f"You're on {on} of the {len(x['pages'])} pages we opened."
    return out


def merge(audit_data, findings, settled=None):
    """The agent's findings complete or overrule the script, but only with evidence."""
    points, problems = {}, []
    for n, name in POINTS.items():
        a = audit_data.get("points", {}).get(str(n), {"status": "check"})
        if settled and n in settled:
            a = {"status": "fix", "problems": [settled[n]]}
        f = (findings.get("points") or {}).get(str(n), {})
        status = f.get("status", a["status"])
        if status not in STATUSES:
            problems.append(f"Step {n}: status must be one of {', '.join(STATUSES)}.")
            status = "check"
        why = f.get("evidence") or " ".join(a.get("problems") or a.get("to_confirm") or a.get("evidence") or []) or a.get("todo", "")
        if f.get("status") in ("pass", "fix") and not f.get("evidence"):
            problems.append(f"Step {n}: '{f['status']}' needs evidence, so it stays unchecked.")
            status = "check"
        points[n] = {"name": name, "status": status, "why": clean(str(why)), "fix": clean(str(f.get("fix", "")))}
    return points, problems


def fix_first(points, findings):
    top = [t for t in findings.get("fix_first", []) if isinstance(t, dict) and t.get("title")]
    if not top:
        order = [1, 6, 5, 3, 2, 4, 7]  # blockers first, then what decides the pick
        top = [{"title": points[n]["fix"] or points[n]["name"], "why": points[n]["why"]} for n in order if points[n]["status"] == "fix"]
    return top[:3]


LABEL = {"pass": "PASS", "fix": "FIX", "check": "CHECK"}


def open_points(points):
    n = sum(p["status"] == "check" for p in points.values())
    return f"{n} to check" if n else ""


def scoreboard(site, points, top):
    score = sum(p["status"] == "pass" for p in points.values())
    lines = [f"AGENTIC-SEO   {site}   {score} of 7" + (f" ({open_points(points)})" if open_points(points) else ""), ""]
    lines += [f"{n}  {p['name']:<34}{LABEL[p['status']]}" for n, p in points.items()]
    if top:
        lines += ["", "FIX FIRST"] + [x for i, t in enumerate(top, 1) for x in wrap(t["title"], f"{i}  ", "   ")]
    return "\n".join(lines)


def to_markdown(data, points, top, files, history, ans=None, x=None):
    score = sum(p["status"] == "pass" for p in points.values())
    out = [f"# {data['site']}: {score} of 7", "", f"Checked on {data['date']} with agentic-seo." + (f" {open_points(points)}." if open_points(points) else ""), ""]
    if len(history) > 1:
        out += [f"Last time you had {history[-2]['score']} of 7 ({history[-2]['date']}).", ""]
    if top:
        out += ["## Fix these first", ""]
        out += [f"{i}. **{t['title']}** {t.get('why', '')}".rstrip() for i, t in enumerate(top, 1)] + [""]
    out += ["## The 7 steps", "", "| | Step | Result | What we saw |", "|---|---|---|---|"]
    esc = lambda s: str(s).replace("|", "\\|")
    out += [f"| {n} | {p['name']} | {LABEL[p['status']]} | {esc(p['why'])} |" for n, p in points.items()]
    row = lambda cells: "| " + " | ".join(esc(c) for c in cells) + " |"
    link = lambda f: f"[{f}](fixes/{urllib.parse.quote(f)})"
    if ans:
        for t in tracker(ans):
            head, rows = tracker_table(t, ans["brand"])
            out += ["", f"## {tracker_title(t, ans)}", "", f"{len(t['shared'])} questions. How many answers pick each one:", "", row(head), "|---" * len(head) + "|"] + [row(r) for r in rows]
        out += ["", f"Ask the same questions again on {next_month(max(r['date'] for r in ans['rows']))}. The answers are in [answers/](answers), the counts in [tracker.csv](tracker.csv)."]
        out += ["", "## Why you lose", "", f"| Out of {len(latest(ans))} answers | What AI does | What to do |", "|---|---|---|"] + [row((n, *LOSSES[k])) for k, n in losses(ans)]
        n, names = added_names(ans)
        if names:
            out += ["", "## Names AI typed by itself", "", f"No buyer said them. AI put them in its own searches, counted over {n} answers.", "", "| Name | Answers |", "|---|---|"] + [row(x_) for x_ in names[:8]]
            out += [row(("You", 0))] if not any(name == ans["brand"] for name, _ in names) else []
        if n:
            out += ["", "## What else it searched for", "", f"| Topic | Out of {n} answers |", "|---|---|"] + [row((t, c)) for c, t in topics(ans) if c]
    if x and x["facts"]:
        out += ["", "## Your pages disagree", "", "An agent can read any of these. Keep one, on every page.", "", "| Fact | What your pages say | Use this everywhere |", "|---|---|---|"]
        out += [row((d["fact"], "; ".join(f"{v['value']} on {v['page']}" for v in d["says"]), d.get("use", "ASK THE OWNER"))) for d in x["facts"]]
    if x and x["rival"]:
        r = x["rival"]
        out += ["", f"## Why AI picks {r['name']}" if x["asked"] else f"## {r['name']} next to you", ""] + ([f"On \"{r['question']}\"", ""] if r.get("question") else [])
        out += [row(("", r["name"], "You")), "|---|---|---|"]
        out += [row((w.get("what", ""), f"[{w['them']}]({w['source']})" if w.get("source") else w.get("them", ""), w.get("you", ""))) for w in r["rows"]]
        if r.get("against"):
            out += ["", f"What AI says against {r['name']}:", ""] + [f"- {a['text']} ({a['answers']} answers)" for a in r["against"]]
        out += ["", f"**Your opening:** {r['opening']}"] if r.get("opening") else []
        out += ["", "This is what an agent can see. It's a likely reason, not proof."]
    if x and x["pages"]:
        asked = any(p["answers"] for p in x["pages"])
        if x["on_lists"]:
            out += ["", "## Who the lists name", "", "From a web search. No AI was asked yet.", "", "| Name | Lists |", "|---|---|"] + [row((name, f"{c} of {len(x['pages'])}")) for name, c in x["on_lists"][:8]]
            out += [row(("You", f"{sum(bool(p.get('names_you')) for p in x['pages'])} of {len(x['pages'])}"))]
        out += ["", "## Pages AI reads", "", "Answers = how many of the newest answers cite it."] if asked else ["", "## Pages a search finds"]
        out += ["", "| Answers | Page | Who's on it |" if asked else "| | Page | Who's on it |", "|---|---|---|"]
        out += [row((p["answers"] if asked else "", f"[{p.get('title') or page_key(p['url'])}]({p['url']})", names_on(p))) for p in x["pages"]]
    if x and x["plan"]:
        out += ["", "## Pages to publish, in this order", "", "| | Buyer question | AI picks today | Your page |", "|---|---|---|---|"]
        out += [row((i, p["question"], p.get("picked") or p.get("why", ""), link(p["file"]) if p["file"] else "Next")) for i, p in enumerate(x["plan"], 1)]
    if x and x["pitches"]:
        out += ["", "## Pitches to send", ""]
        out += [f"{i}. " + (f"[{p['to']}]({p['url']})" if p.get("url") else p["to"]) + (f": {p['why']}" if p.get("why") else "") + (f" {link(p['file'])}" if p["file"] else "")
                for i, p in enumerate(x["pitches"], 1)]
    if files:
        out += ["", "## Your fixes, already written", ""] + [f"- [{f}](fixes/{urllib.parse.quote(f)})" for f in files]
    if x:
        out += ["", "## Free data only you can open", ""] + [f"- **{t}.** {d}" for t, d in FREE_DATA]
    if data.get("notes"):
        out += ["", "## Notes", ""] + [f"- {n}" for n in data["notes"]]
    out += ["", "This shows what an agent can read and do on your site. Nobody can promise you a ranking or a sale.", ""]
    return "\n".join(out)


CSS = """
:root{--ink:#0a0a0a;--dim:#6b6f76;--line:#e6e7ea;--bg:#fff;--ok:#0a7d38;--bad:#c4281c;--soft:#f5f6f7}
@media(prefers-color-scheme:dark){:root{--ink:#f5f5f6;--dim:#9a9fa8;--line:#2a2c30;--bg:#0c0d0e;--ok:#45c878;--bad:#ff7a6e;--soft:#17181a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.45 -apple-system,"SF Pro Text",system-ui,sans-serif}
main{max-width:680px;margin:0 auto;padding:56px 24px 40px}
.site{color:var(--dim);font-size:19px;overflow-wrap:anywhere}h1{font-size:64px;line-height:1;letter-spacing:-.035em;font-weight:600;margin:6px 0 10px}
.past{color:var(--dim);margin:0}h2{font-size:22px;letter-spacing:-.01em;font-weight:600;margin:44px 0 6px}
ol,ul{list-style:none;margin:0;padding:0}li{border-top:1px solid var(--line);padding:16px 0;display:grid;grid-template-columns:28px 1fr auto;gap:2px 10px}
li>.n{color:var(--dim);font-variant-numeric:tabular-nums}li>b{font-weight:600;overflow-wrap:anywhere}li>p{grid-column:2/4;margin:2px 0 0;color:var(--dim);font-size:15px;overflow-wrap:anywhere}
.s{font-weight:600;font-size:15px;white-space:nowrap}.pass{color:var(--ok)}.fix{color:var(--bad)}.check{color:var(--dim)}
table{width:100%;border-collapse:collapse;font-size:15px;margin:8px 0 0}td,th{border-top:1px solid var(--line);padding:10px 12px 10px 0;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{border:0;color:var(--dim);font-weight:400}td:first-child{font-weight:600}tr.you td{color:var(--bad);font-weight:600}table.num td{font-variant-numeric:tabular-nums}a{color:inherit}.open{margin:14px 0 0}.sub{color:var(--dim);margin:2px 0 0;font-size:15px}
.files a{color:inherit}.files li{display:block}footer{margin-top:44px;color:var(--dim);font-size:14px}footer a{color:inherit}
"""


def extras_html(ans, x, e):
    out = ""
    a = lambda url, text: f"<a href='{e(url)}'>{e(text)}</a>" if re.match(r"https?://", str(url or "")) else e(text)
    ready = lambda f: f"<a href='fixes/{e(urllib.parse.quote(f))}'>{e(f)}</a>" if f else "Next"
    for t in tracker(ans) if ans else []:
        head, rows = tracker_table(t, ans["brand"])
        out += f"<h2>{e(tracker_title(t, ans))}</h2><table class=num><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>"
        out += "".join(f"<tr{' class=you' if r is rows[-1] else ''}>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
    if ans:
        out += f"<p class=sub>Ask the same questions again on {e(day(next_month(max(r['date'] for r in ans['rows']))))}.</p>"
        grid = lambda rows, cls="num": f"<table class={cls}>" + "".join(f"<tr{' class=you' if r[0] == 'You' else ''}>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
        out += f"<h2>Why you lose</h2><p class=sub>Out of {len(latest(ans))} answers.</p>" + grid([(n, *LOSSES[k]) for k, n in losses(ans)])
        n, names = added_names(ans)
        if names:
            mine = [] if any(name == ans["brand"] for name, _ in names) else [("You", f"0 of {n}")]
            out += "<h2>Names AI typed by itself</h2><p class=sub>No buyer said them. AI put them in its own searches.</p>" + grid([(name, f"{c} of {n}") for name, c in names[:6]] + mine)
        if n:
            out += "<h2>What else it searched for</h2>" + grid([(t, f"{c} of {n}") for c, t in topics(ans)[:5] if c])
    if x["facts"]:
        out += "<h2>Your pages disagree</h2><p class=sub>An agent can read any of these. Keep one, on every page.</p><ol>" + "".join(
            f"<li><span class=n>{i}</span><b>{e(d['fact'])}</b><span></span><p>{'<br>'.join(e(v['value'] + ' on ' + v['page']) for v in d['says'])}</p>"
            + (f"<p><b>Use:</b> {e(d['use'])}</p>" if d.get("use") else "") + "</li>" for i, d in enumerate(x["facts"], 1)) + "</ol>"
    if x["rival"]:
        r = x["rival"]
        out += (f"<h2>Why AI picks {e(r['name'])}</h2>" if x["asked"] else f"<h2>{e(r['name'])} next to you</h2>") + (f"<p class=sub>{e(r['question'])}</p>" if r.get("question") else "")
        out += f"<table><tr><th></th><th>{e(r['name'])}</th><th>You</th></tr>" + "".join(
            f"<tr><td>{e(w.get('what', ''))}</td><td>{a(w.get('source'), w.get('them', ''))}</td><td>{e(w.get('you', ''))}</td></tr>" for w in r["rows"]) + "</table>" + ("<ul class=files>" + "".join(f"<li>AI says against it: {e(a_['text'])} <span class=n>({e(a_['answers'])} answers)</span></li>" for a_ in r.get("against", [])) + "</ul>" if r.get("against") else "") + (f"<p class=open><b>Your opening:</b> {e(r['opening'])}</p>" if r.get("opening") else "") + "<p class=sub>This is what an agent can see. It's a likely reason, not proof.</p>"
    li = lambda n, title, status, text: f"<li><span class=n>{n}</span><b>{title}</b><span></span>" + (f"<p>{e(text)}</p>" if text else "") + (f"<p>{status}</p>" if status else "") + "</li>"
    if x["pages"]:
        asked = any(p["answers"] for p in x["pages"])
        if x["on_lists"]:
            n = len(x["pages"])
            out += "<h2>Who the lists name</h2><p class=sub>From a web search. No AI was asked yet.</p><table class=num>" + "".join(f"<tr><td>{e(name)}</td><td>{c} of {n}</td></tr>" for name, c in x["on_lists"][:6])
            out += f"<tr class=you><td>You</td><td>{sum(bool(p.get('names_you')) for p in x['pages'])} of {n}</td></tr></table>"
        out += "<h2>Pages AI reads</h2><p class=sub>And how many of the newest answers cite each one.</p><ol>" if asked else "<h2>Pages a search finds</h2><ol>"
        out += "".join(li(f"{p['answers']}x" if asked else i, a(p["url"], p.get("title") or page_key(p["url"])), "", names_on(p)) for i, p in enumerate(x["pages"], 1)) + "</ol>"
    if x["plan"]:
        out += "<h2>Pages to publish, in this order</h2><ol>" + "".join(
            li(i, e(p["question"]), ready(p["file"]), f"AI picks {p['picked']}" if p.get("picked") else p.get("why", "")) for i, p in enumerate(x["plan"], 1)) + "</ol>"
    if x["pitches"]:
        out += "<h2>Pitches to send</h2><ol>" + "".join(li(i, a(p.get("url"), p["to"]), ready(p["file"]) if p["file"] else "", p.get("why", "")) for i, p in enumerate(x["pitches"], 1)) + "</ol>"
    out += "<h2>Free data only you can open</h2><ol>" + "".join(li(i, e(t), "", d) for i, (t, d) in enumerate(FREE_DATA, 1)) + "</ol>"
    return out


def to_html(data, points, top, files, history, ans=None, x=None):
    e = lambda s: html.escape(str(s), quote=True)
    score = sum(p["status"] == "pass" for p in points.values())
    word = {"pass": "Pass", "fix": "Fix", "check": "Check"}
    past = f"<p class=past>{e(history[-2]['score'])} of 7 on {e(history[-2]['date'])}</p>" if len(history) > 1 else ""
    first = "".join(f"<li><span class=n>{i}</span><b>{e(t['title'])}</b><span></span>" + (f"<p>{e(t['why'])}</p>" if t.get("why") else "") + "</li>"
                    for i, t in enumerate(top, 1))
    rows = "".join(f"<li><span class=n>{n}</span><b>{e(p['name'])}</b><span class='s {p['status']}'>{word[p['status']]}</span><p>{e(p['why'])}</p></li>"
                   for n, p in points.items())
    fx = "".join(f"<li><a href='fixes/{urllib.parse.quote(f)}'>{e(f)}</a></li>" for f in files)
    return (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{e(data['site'])}: {score} of 7</title><style>{CSS}</style><main><div class=site>{e(data['site'])}</div>"
            f"<h1>{score} of 7</h1>" + (f"<p class=past>{open_points(points)}</p>" if open_points(points) else "") + past + (f"<h2>Fix these first</h2><ol>{first}</ol>" if first else "") +
            f"<h2>Can AI agents find you and buy?</h2><ol>{rows}</ol>" + (extras_html(ans, x, e) if x else "") + (f"<h2>Your fixes, already written</h2><ul class=files>{fx}</ul>" if fx else "") +
            f"<footer>Checked on {e(data['date'])}. This shows what an agent can read and do on your site. Nobody can promise you a ranking or a sale. "
            "Made with agentic-seo, free and open source by <a href='https://tryforward.ai'>Forward</a>.</footer></main></html>")


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def make_report(folder):
    data = load(os.path.join(folder, "audit.json"), None)
    if not data:
        sys.exit(f"Nothing in {folder}/ yet. Run the audit first.")
    try:
        findings = load(os.path.join(folder, "findings.json"), {})
    except ValueError as e:
        sys.exit(f"findings.json is not valid JSON: {e}")
    ans = read_answers(folder)
    x = extras(folder, findings, ans, data)
    points, problems = merge(data, findings, from_answers(ans, x))
    problems += (ans["notes"] if ans else []) + x["notes"]
    top = fix_first(points, findings)
    fixdir = os.path.join(folder, "fixes")
    files = sorted(os.path.relpath(os.path.join(base, f), fixdir).replace(os.sep, "/") for base, _, names in os.walk(fixdir) for f in names if not f.startswith("."))
    hpath = os.path.join(folder, "history.json")
    history = [h for h in load(hpath, []) if h.get("date") != data["date"]]
    history.append({"date": data["date"], "score": sum(p["status"] == "pass" for p in points.values()),
                    "points": {str(n): p["status"] for n, p in points.items()}})
    write(hpath, json.dumps(history, indent=2))
    write(os.path.join(folder, "report.md"), to_markdown(data, points, top, files, history, ans, x))
    write(os.path.join(folder, "report.html"), to_html(data, points, top, files, history, ans, x))
    if ans:
        tracker_csv(ans, os.path.join(folder, "tracker.csv"))
    print("\n".join([scoreboard(data["site"], points, top)] + (picks_text(ans) if ans else []) + extras_text(x)))
    for p in problems:
        print("note: " + p, file=sys.stderr)
    print(f"\nReport: {os.path.join(folder, 'report.html')}")


LIVE_BOTS = {"ChatGPT-User": "ChatGPT", "Claude-User": "Claude", "Perplexity-User": "Perplexity", "MistralAI-User": "Mistral", "DuckAssistBot": "DuckDuckGo"}
LOG_LINE = re.compile(r'"(?:GET|HEAD) (\S+)[^"]*" (\d{3})')


def show_log(path):
    """Pages that assistants opened while a person was waiting for an answer. Reads the file on this computer and sends nothing."""
    pages, dead, who = collections.Counter(), collections.Counter(), collections.Counter()
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                bot = next((b for b in LIVE_BOTS if b in line), None)
                m = LOG_LINE.search(line) if bot else None
                if m and not re.search(r"\.(?:js|css|png|jpe?g|svg|webp|ico|woff2?)(?:\?|$)|^/robots\.txt", m[1]):
                    page = m[1].split("?")[0]
                    who[LIVE_BOTS[bot]] += 1
                    pages[page] += 1
                    dead[page] += m[2] in ("404", "410")
    except OSError as e:
        sys.exit(f"Could not read {path}: {e.strerror}")
    if not who:
        print("No page opened by ChatGPT, Claude or Perplexity for a person in this log.")
        return
    print("OPENED FOR A PERSON WHO WAS ASKING\n" + "\n".join(f"{n:>5}  {w}" for w, n in who.most_common()))
    print("\nYOUR PAGES THEY OPENED\n" + "\n".join(f"{n:>5}  {p}" for p, n in pages.most_common(15)))
    if +dead:
        print("\nDEAD PAGES THEY HIT, redirect these\n" + "\n".join(f"{n:>5}  {p}" for p, n in (+dead).most_common(10)))
    print("\nNames in a log can be faked, so treat small numbers with care.")


def show_answers(folder):
    ans = read_answers(folder)
    if not ans:
        sys.exit(f"No answers in {folder}/answers/ yet. Save them as answers/2026-01-31/chatgpt/q1-1.md.")
    tracker_csv(ans, os.path.join(folder, "tracker.csv"))
    lines = picks_text(ans)[1:] + ["", "FIRST PICK, BY QUESTION"]
    for i, q in enumerate(ans["questions"], 1):
        lines += [f"{i}  {q}", f"   {first_pick(ans, i) or 'not asked yet'}"]
    lines += ["", "PAGES TO OPEN, most read first"] + [f"{n}x  https://{p}" for p, n in pages_read(ans)[:12]]
    print("\n".join(lines))
    for n in ans["notes"]:
        print("note: " + n, file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check whether AI agents can find, compare and buy from a website.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="read a site and write audit.json and fixes/")
    a.add_argument("site")
    a.add_argument("--page", action="append", default=[], help="also read this URL (a product or pricing page); repeat if needed")
    a.add_argument("--name", help="name to show in the report, for a local or staging copy")
    a.add_argument("--no-bot-check", action="store_true", help="skip the four requests that use AI crawler names")
    a.add_argument("--out", default="agentic-seo")
    q = sub.add_parser("answers", help="count who the saved AI answers pick and which pages they read")
    q.add_argument("--out", default="agentic-seo")
    g = sub.add_parser("log", help="show the pages AI opens for a person who is asking, from your server log")
    g.add_argument("file")
    r = sub.add_parser("report", help="write report.html and report.md")
    r.add_argument("--out", default="agentic-seo")
    args = ap.parse_args(argv)
    if args.cmd == "log":
        show_log(args.file)
        return 0
    if args.cmd == "answers":
        show_answers(args.out)
        return 0
    if args.cmd == "report":
        make_report(args.out)
        return 0
    data, fixes = audit(args.site, args.page, not args.no_bot_check, log=lambda s: print(s, file=sys.stderr))
    if data.get("error"):
        print(f"Could not read {args.site}: {data['error']}", file=sys.stderr)
        return 2
    if args.name:
        data["site"] = args.name
    write(os.path.join(args.out, "audit.json"), json.dumps(data, indent=2, ensure_ascii=False))
    for name, text in fixes.items():
        write(os.path.join(args.out, "fixes", name), text)
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
