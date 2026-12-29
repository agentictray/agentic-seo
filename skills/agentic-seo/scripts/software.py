#!/usr/bin/env python3
"""agentic-seo for software: check if your customers' AI agents have a reason to drop your product.

  python3 software.py audit  acme.com            read the public site, docs, status page and API errors
  python3 software.py usage  events.csv          find the accounts whose agents went quiet
  python3 software.py report                     merge it all with findings.json, write the report

Standard library only. The audit sends at most 40 plain GET requests with a pause
between them. It never logs in, never sends a key, never tries to hit a rate limit
and sends no telemetry. The usage command works offline.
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

VERSION = "1.3.2"
UA = "Mozilla/5.0 (compatible; agentic-seo-software/1.3)"
FOLDER = os.path.join("agentic-seo", "software")
MAX_REQUESTS = 40
SILENCE_OK = 60          # minutes without an update during a major outage
QUIET_DAYS = 14          # an agent that called before and not in these days has gone quiet
POINTS = {
    1: "It hits a limit mid-job",
    2: "You go down and say nothing",
    3: "Your error is a dead end",
    4: "It can't log in",
    5: "Your API does less than your app",
    6: "It can't see the price or the way out",
    7: "It left and you didn't notice",
}
STATUSES = ("pass", "fix", "check")
WORDS = {"pass": "SAFE", "fix": "FIX", "check": "CHECK"}

UNIT = r"(?:seconds?|secs?|s|minutes?|mins?|hours?|hrs?|h|days?|months?)"
LIMIT_RE = re.compile(
    rf"\b\d[\d,.]*\s?[km]?\+?\s+(?:[\w-]+\s+){{0,2}}?(?:requests?|calls?|queries|reqs?|operations|messages)\s*"
    rf"(?:/|per|every|each|an?|in(?: any)?)\s*(?:\d+[\s-]*)?{UNIT}\b"
    rf"|\b\d[\d,.]*\s?[km]?\s?(?:rpm|rps|req/s|req/min|requests/{UNIT})\b", re.I)
RETRY_RE = re.compile(r"\bretry[- ]after\b|\b(?:x-)?rate-?limit-(?:remaining|reset|limit|policy)\b|\bratelimit\b(?=[`:\s]*(?:header|:))", re.I)
TOO_MANY = re.compile(r"\b429\b|too many requests", re.I)
MORE_RE = re.compile(r"[$€£]\s?\d[\d.,]*\s*(?:per|for each|for every|/|each)\s*(?:extra |additional )?[\d,.]*\s?[km]?\s*(?:extra |additional |api )*(?:requests?|calls?|operations)"
                     r"|\b(?:overages?|pay[- ]as[- ]you[- ]go|(?:extra|additional) (?:api )?(?:calls|requests))\b", re.I)
KEYS_RE = re.compile(r"\bapi[ -]?keys?\b|\baccess tokens?\b|\bservice accounts?\b|\bbearer\b", re.I)
SCOPE_RE = re.compile(r"\b(?:fine-?grained|scoped|scopes?|read[- ]only (?:key|token)|permissions?)\b", re.I)
EXPORT_RE = re.compile(r"\b(?:bulk |data |full )?exports?\b(?! (?:type|const|default|function|interface|class|async|enum|let|var)\b)[^.\n]{0,80}\b(?:csv|json|parquet|data|all|everything|api|s3)\b"
                       r"|\b(?:download|take out) (?:all )?your data\b", re.I)
NOTICE_RE = re.compile(r"[^.\n]{0,140}\b(?:\d{1,3}|thirty|sixty|ninety)\)?[- ](?:calendar |business )?days?\b[^.\n]{0,140}", re.I)
PRICE_CHANGE = re.compile(r"\b(?:chang|increas|rais|adjust|modif|updat|revis)\w*\b[^.\n]{0,80}\b(?:prices?|pricing|fees?)\b"
                          r"|\b(?:prices?|pricing|fees?)\b[^.\n]{0,80}\b(?:chang|increas|rais|adjust|modif|updat|revis)\w*\b", re.I)
LATE = re.compile(r"\b(?:late|overdue|unpaid|suspend\w*|failure|past due|refund\w*)\b", re.I)
AGENT_LOGIN = re.compile(r"agent_auth|agentic registration|oauth-protected-resource|/agent/identity", re.I)
MONEY = re.compile(r"(?:US\$|[$€£])\s?\d(?:[\d.,]*\d)?|\b\d[\d.,]*\s?(?:€|£|USD\b|EUR\b|GBP\b)")
NEXT_STEP = re.compile(r"https?://|\bheaders?\b|\bauthorization\b|\bbearer\b|\bapi[ _-]?keys?\b|\bcreate (?:a|an|your)\b|\blog ?in\b|"
                       r"\bsign ?in\b|\bcall\b|\buse\b|\btry\b|\bsee\b|\bdid you mean\b", re.I)

LINK_KINDS = [  # first match wins; tested against link text, then the address
    ("status", re.compile(r"\b(?:system |service )?status\b|\buptime\b", re.I)),
    ("limits", re.compile(r"\b(?:rate|api|usage|request)[-_ ]?limit(?:s|ing)?\b|\bquotas?\b|\bthrottling\b", re.I)),
    ("errors", re.compile(r"\berrors?\b|\berror[-_ ](?:codes?|handling)\b|\bstatus[-_ ]codes?\b", re.I)),
    ("login", re.compile(r"\bauthentication\b|\bauthori[sz]ation\b|\bapi[-_ ]?keys?\b|\boauth\b|\baccess[-_ ]tokens?\b", re.I)),
    ("export", re.compile(r"\bexport(?:s|ing)?\b|\bdata[-_ ]portability\b|\bmigrat(?:e|ion) (?:from|away)\b|\bbackups?\b", re.I)),
    ("mcp", re.compile(r"\bmcp\b", re.I)),
    ("changes", re.compile(r"\bchangelog\b|\bdeprecations?\b|\bversioning\b|\brelease[-_ ]notes\b", re.I)),
    ("pricing", re.compile(r"\bpricing\b|\bprices\b|\bplans?\b", re.I)),
    ("jobs", re.compile(r"\bfeatures?\b|\bproduct\b|\bwhat you can do\b|\buse[-_ ]cases?\b", re.I)),
    ("terms", re.compile(r"\bterms\b|\bsla\b|\bservice[-_ ]level\b", re.I)),
    ("docs", re.compile(r"\bdocs?\b|\bdocumentation\b|\bdevelopers?\b|\bapi(?:[-_ ]reference)?\b", re.I)),
]
TWO_PART = {"co.uk", "com.au", "co.nz", "co.jp", "com.br", "co.in", "co.za", "com.sg", "com.mx"}


# ---------------------------------------------------------------- reading

class Reader:
    """Plain GET requests with a hard cap, a pause and a cache."""

    def __init__(self, pause=0.5, limit=MAX_REQUESTS, log=lambda s: None):
        self.pause, self.limit, self.log, self.seen, self.count = pause, limit, log, {}, 0

    def get(self, url):
        url = url.split("#")[0]
        if url in self.seen:
            return self.seen[url]
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            return {"status": None, "error": "only http and https are read", "url": url, "body": "", "headers": {}}
        if self.count >= self.limit:
            return {"status": None, "error": f"stopped at {self.limit} requests", "url": url, "body": "", "headers": {}}
        if self.count:
            time.sleep(self.pause)
        self.count += 1
        self.log(f"  reading {url}")
        self.seen[url] = r = fetch(url)
        return r


def fetch(url, limit=4_000_000, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "text/html,application/json,text/markdown,*/*;q=0.8", "Accept-Encoding": "gzip, deflate"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, status, final, hdrs = r.read(limit), r.status, r.geturl(), r.headers
    except urllib.error.HTTPError as e:
        try:
            raw = e.read(limit)
        except Exception:
            raw = b""
        status, final, hdrs = e.code, e.geturl() or url, e.headers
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
    return {"status": status, "error": None, "url": final, "body": body, "headers": {k.lower(): v for k, v in hdrs.items()}}


class Page(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "title"}
    MENU = {"nav", "footer"}  # their links count, their words don't
    BLOCK = {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "section", "article", "td", "th", "button", "a", "header",
             "footer", "nav", "main", "ul", "ol", "table", "pre"}

    def __init__(self, url, body):
        super().__init__(convert_charrefs=True)
        self.url, self.parts, self.links, self._skip, self._menu, self._a = url, [], [], 0, 0, None
        if re.search(r"<(?:html|body|head|!doctype)", body[:3000], re.I):
            try:
                self.feed(body)
                self.close()
            except Exception:
                pass
        else:  # markdown or plain text
            self.parts = [body]
            self.links = [(u, clean(t)) for t, u in re.findall(r"\[([^\]\n]{1,200})\]\(([^)\s]+)", body)]
        self.text = re.sub(r"[ \t\r\f\v\xa0]+", " ", "".join(self.parts))

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        if tag in self.MENU:
            self._menu += 1
        if tag in self.BLOCK:
            self.parts.append("\n")
        href = dict(attrs).get("href")
        if tag == "a" and href:
            self._a = [href, ""]

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        if tag in self.MENU:
            self._menu = max(0, self._menu - 1)
        if tag == "a" and self._a:
            self.links.append((self._a[0], clean(self._a[1])))
            self._a = None
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            if not self._menu:
                self.parts.append(data)
            if self._a:
                self._a[1] += data


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def root_domain(host):
    host = host.split(":")[0].lower()
    if re.fullmatch(r"[\d.]+", host):
        return host
    parts = host.split(".")
    return ".".join(parts[-3:] if ".".join(parts[-2:]) in TWO_PART else parts[-2:])


def ours(url, root):
    """Same company: the domain itself or a subdomain, also status-acme.com and acmestatus.com."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    name = root.split(".")[0]
    return root_domain(host) == root or ("status" in host and len(name) > 3 and name in host)


def quote(text, m, width=110, most=320):
    """Whole sentences around the match, so the part that hurts isn't cut off."""
    s, e = max(0, m.start() - width), min(len(text), m.end() + width)
    start = max(text.rfind(x, s, m.start()) for x in ("\n", ". ", "! ", "? "))
    ends = [i for i in (text.find(x, e) for x in ("\n", ". ", "! ", "? ")) if i >= 0]
    stop = min(ends, default=len(text)) + 1
    if stop - s > most:
        near = [i for i in (text.rfind(x, m.end(), e) for x in ("\n", ". ")) if i >= 0]
        stop = max(near) + 1 if near else e
    out = text[start + 1 if start >= 0 else s:stop]
    if start < 0 and s:
        out = out.split(" ", 1)[-1]
    return clean(out)


# ---------------------------------------------------------------- finding the pages

def classify(links, base, root):
    found = collections.defaultdict(list)
    for href, text in links:
        try:
            url = urllib.parse.urljoin(base, href).split("#")[0]
            parts = urllib.parse.urlsplit(url)
        except ValueError:
            continue
        if parts.scheme not in ("http", "https") or not ours(url, root):
            continue
        path = re.sub(r"[-_/.]", " ", parts.path)
        host = parts.hostname or ""
        kind = None
        if len(text) <= 60:
            kind = next((k for k, rx in LINK_KINDS if rx.search(text)), None)
        kind = kind or next((k for k, rx in LINK_KINDS if rx.search(path)), None)
        if host.startswith("status."):
            kind = "status"
        elif kind == "status":  # "Order status" is not a status page
            kind = "status" if "status" in host or re.fullmatch(r"/(?:system-)?status/?", parts.path) else None
        elif not kind and re.match(r"(?:docs?|developers?|api)\.", host):
            kind = "docs"
        if kind and url not in found[kind]:
            found[kind].append(url)
    return found


def as_json(r):
    if r["status"] and r["body"].lstrip()[:1] in ("{", "["):
        try:
            return json.loads(r["body"])
        except ValueError:
            return None
    return None


def is_html(r):
    return "html" in r["headers"].get("content-type", "") or bool(re.match(r"\s*<(?:!doctype|html)", r["body"], re.I))


def read_openapi(rd, urls):
    for u in urls:
        data = as_json(rd.get(u))
        if isinstance(data, dict) and isinstance(data.get("paths"), dict) and data["paths"]:
            return u, data
    return None, None


def openapi_facts(url, spec):
    counts, ops, documented_429, exports = collections.Counter(), [], 0, []
    for path, item in spec["paths"].items():
        if not isinstance(item, dict):
            continue
        for method, op in item.items():
            if method not in ("get", "post", "put", "patch", "delete") or not isinstance(op, dict):
                continue
            counts[method] += 1
            label = clean(op.get("summary") or op.get("operationId") or "")
            ops.append(f"{method.upper()} {path}" + (f"  {label}" if label else ""))
            if "429" in (op.get("responses") or {}):
                documented_429 += 1
            if re.search(r"export|backup|dump", f"{path} {label}", re.I) and not re.search(r"audit|log\b|logs\b|invoice", path, re.I):
                exports.append(f"{method.upper()} {path}")
    return {"url": url, "operations": sum(counts.values()), "by_method": dict(counts), "list": ops,
            "with_429": documented_429, "exports": exports[:5]}


def api_targets(spec_url, spec, texts, root, given=None):
    """Addresses to ask once without a key, to see what the 401 says."""
    out = []
    if given:
        out.append(given)
    if spec:
        servers = spec.get("servers") or [{}]
        base = servers[0].get("url", "") if isinstance(servers[0], dict) else ""
        base = urllib.parse.urljoin(spec_url, base or "/")
        if "{" not in base and ours(base, root):
            top = spec.get("security")
            for path, item in spec["paths"].items():
                op = item.get("get") if isinstance(item, dict) else None
                if isinstance(op, dict) and "{" not in path and (op.get("security") or (top and op.get("security") is None)):
                    needs = [p for p in (op.get("parameters") or []) if isinstance(p, dict) and p.get("required")]
                    if not needs:
                        out.append(base.rstrip("/") + path)
    for text in texts:
        for m in re.finditer(r"https://[\w.-]+(?:/[\w./-]*)?", text):
            u = m.group(0).rstrip("./-")
            p = urllib.parse.urlsplit(u)
            after = text[m.end():m.end() + 1]
            if ours(u, root) and after not in "{<:$[" + "?" and re.search(r"^api\.|/api/|/v\d+/", (p.hostname or "") + p.path) \
                    and not re.search(r"\.(?:md|html|png|svg|json|ya?ml|js|css)$|/docs?/|/reference|/guides?/", p.path):
                out.append(u)
    seen = list(dict.fromkeys(out))
    first = seen[:1] if given else []
    return (first + sorted((u for u in seen if u not in first), key=lambda u: u.count("/") < 4))[:3]


def message_of(r):
    data = as_json(r)
    texts = []

    def dig(node, depth=0):
        if isinstance(node, dict) and depth < 4:
            for k, v in node.items():
                if isinstance(v, str) and re.search(r"error|message|detail|title|hint|suggest|help|doc|url|link|next|action|fix", k, re.I):
                    texts.append(v)
                else:
                    dig(v, depth + 1)
        elif isinstance(node, list) and depth < 4:
            for v in node[:3]:
                dig(v, depth + 1)
    dig(data)
    if texts:
        return clean(" | ".join(dict.fromkeys(texts)))[:300]
    return "" if is_html(r) else clean(r["body"])[:300]


def error_facts(r):
    h = r["headers"]
    msg = message_of(r)
    return {"url": r["url"], "status": r["status"], "error": r["error"], "json": as_json(r) is not None, "html": is_html(r),
            "message": msg, "next_step": bool(NEXT_STEP.search(msg)) or "resource_metadata" in h.get("www-authenticate", ""),
            "www_authenticate": h.get("www-authenticate", "")[:200],
            "limit_headers": {k: v[:80] for k, v in h.items() if re.search(r"rate-?limit|^retry-after$", k)}}


# ---------------------------------------------------------------- status page

def when(s):
    if not isinstance(s, str):
        return None
    try:
        t = datetime.datetime.fromisoformat(re.sub(r"\.\d+", "", s.replace("Z", "+00:00")))
    except ValueError:
        return None
    return t.astimezone(datetime.timezone.utc) if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def outages(data, now=None, days=180):
    """Length and longest silence of each outage, from the public incident feed most status pages share."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    rows = []
    for i in data.get("incidents") or []:
        if not isinstance(i, dict) or i.get("impact") == "maintenance" or i.get("scheduled_for"):
            continue
        posts = []
        for u in i.get("incident_updates") or []:
            t = when(u.get("display_at") or u.get("created_at"))
            if t and u.get("status") != "postmortem":
                posts.append(t)
        posts.sort()
        start = when(i.get("started_at")) or when(i.get("created_at")) or (posts[0] if posts else None)
        if not start or not posts or (now - start).days > days:
            continue
        end = when(i.get("resolved_at"))
        start = min(start, posts[0])
        stop = end or (now if i.get("status") not in ("resolved", "postmortem") else posts[-1])
        marks = [start] + [p for p in posts if p <= stop] + [stop]
        gaps = [(b - a, a) for a, b in zip(marks, marks[1:])]
        worst, since = max(gaps, key=lambda g: g[0])
        rows.append({"name": clean(i.get("name"))[:90], "day": start.date().isoformat(), "impact": i.get("impact") or "none",
                     "minutes": round((stop - start).total_seconds() / 60), "updates": len(posts),
                     "first_word": round((posts[0] - start).total_seconds() / 60),
                     "silence": round(worst.total_seconds() / 60), "silent_from": since.strftime("%H:%M UTC"),
                     "open": not end and i.get("status") not in ("resolved", "postmortem"), "url": i.get("shortlink") or ""})
    return sorted(rows, key=lambda r: r["day"], reverse=True)


def read_status(rd, urls):
    for u in urls:
        r = rd.get(u)
        if r["status"] != 200:
            continue
        base = f"{urllib.parse.urlsplit(r['url']).scheme}://{urllib.parse.urlsplit(r['url']).netloc}"
        page = {"url": r["url"], "feed": None, "outages": []}
        feed = rd.get(base + "/api/v2/incidents.json")
        data = as_json(feed) if feed["status"] == 200 else None
        if isinstance(data, dict) and isinstance(data.get("incidents"), list):
            page.update(feed=base + "/api/v2/incidents.json", outages=outages(data))
            return page
        for path in ("/summary.json", "/index.json", "/api/v1/summary"):
            f = rd.get(base + path)
            if f["status"] == 200 and isinstance(as_json(f), dict):
                page["feed"] = base + path
                break
        return page
    return None


def span(minutes):
    h, m = divmod(int(minutes), 60)
    if h >= 48:
        return f"{h // 24} days"
    return f"{h}h {m}m" if h and m else f"{h}h" if h else f"{m} min"


# ---------------------------------------------------------------- audit

def audit(site, api=None, docs=(), status=None, extra=(), pause=0.5, log=lambda s: None):
    site = site if re.match(r"https?://", site) else ("http://" if re.match(r"localhost|127\.", site) else "https://") + site
    rd = Reader(pause, log=log)
    home = rd.get(site)
    if home["status"] is None:
        raise SystemExit(f"Can't read {site}: {home['error']}")
    parts = urllib.parse.urlsplit(home["url"])
    base, root = f"{parts.scheme}://{parts.netloc}", root_domain(parts.hostname or "")
    pages, found = {}, collections.defaultdict(list)

    def add(kind, r):
        if r["status"] == 200 and r["url"] not in pages and as_json(r) is None:
            pages[r["url"]] = (kind, Page(r["url"], r["body"]))
            for k, urls in classify(pages[r["url"]][1].links, r["url"], root).items():
                found[k] += [u for u in urls if u not in found[k]]
            return True
        return False

    add("home", home)
    local = root == (parts.hostname or "")and re.fullmatch(r"[\d.]+", root)
    name = root
    for u in docs:
        found["docs"].insert(0, u)
    llms = rd.get(base + "/llms.txt")
    if llms["status"] == 200 and not is_html(llms):
        add("index", llms)
    for u in found["docs"][:2] + ([] if found["docs"] or local else [f"https://docs.{name}"]):
        r = rd.get(u)
        add("docs", r)
        p = urllib.parse.urlsplit(r["url"])
        if r["status"] == 200:
            for path in dict.fromkeys(["/llms.txt", "/docs/llms.txt" if p.path.startswith("/docs") else "/llms.txt"]):
                x = rd.get(f"{p.scheme}://{p.netloc}{path}")
                if x["status"] == 200 and not is_html(x):
                    add("index", x)
    for kind, n in (("limits", 2), ("errors", 1), ("login", 2), ("export", 2), ("mcp", 1), ("pricing", 1), ("terms", 1), ("changes", 1), ("jobs", 2)):
        ranked = sorted(found[kind], key=lambda u: (bool(re.search(r"/(?:blog|changelog|news|customers)/", u)), len(u)))
        if not ranked and kind in ("pricing", "terms"):
            ranked = [f"{base}/{kind}"]
        for u in ranked[:n]:
            add(kind, rd.get(u))
    for u in extra:
        add("extra", rd.get(u))

    texts = [p.text for _, p in pages.values()]
    specs = [u for r in rd.seen.values() for u in re.findall(r"https?://[\w./-]*(?:openapi|swagger)[\w.-]*\.json", r["body"][:2_000_000]) if ours(u, root)]
    spec_url, spec = read_openapi(rd, list(dict.fromkeys(specs))[:2] + [base + "/openapi.json", base + "/.well-known/openapi.json"]
                                  + ([] if local else [f"https://api.{name}/openapi.json"]))
    spec_facts = openapi_facts(spec_url, spec) if spec else None

    errors = {}
    targets = api_targets(spec_url, spec, texts, root, api)
    for u in targets:
        r = rd.get(u)
        if r["status"] in (401, 403):
            errors["no_key"] = error_facts(r)
            break
    probe = errors.get("no_key", {}).get("url") or api  # without a 401 it may be the website, not the API
    if probe:
        errors["wrong_address"] = error_facts(rd.get(probe.split("?")[0].rstrip("/").rsplit("/", 1)[0] + "/no-such-address-agentic-seo"))

    login = {}
    hosts = dict.fromkeys([base] + ([f"{urllib.parse.urlsplit(probe).scheme}://{urllib.parse.urlsplit(probe).netloc}"] if probe else []))
    for h in hosts:
        for key, path in (("oauth", "/.well-known/oauth-protected-resource"), ("oauth", "/.well-known/oauth-authorization-server"), ("auth_md", "/auth.md")):
            if key in login:
                continue
            r = rd.get(h + path)
            good = isinstance(as_json(r), dict) if key == "oauth" else not is_html(r) and bool(AGENT_LOGIN.search(r["body"]))
            if r["status"] == 200 and good:
                login[key] = r["url"]

    tried = [status] if status else found["status"][:2] + ([] if local else [f"https://status.{name}"])
    st = read_status(rd, list(dict.fromkeys(tried)))
    blocked = [{"url": u, "error": r["error"]} for u, r in rd.seen.items() if r["status"] is None]
    out = {"tool": f"agentic-seo software {VERSION}", "site": root if not local else parts.netloc, "date": datetime.date.today().isoformat(),
           "requests": rd.count, "not_opened": [u for us in found.values() for u in us if u not in rd.seen][:60], "pages": [{"kind": k, "url": u} for u, (k, _) in pages.items()], "openapi": spec_facts,
           "errors": errors, "login": login, "status_page": st, "status_tried": tried, "not_read": blocked}
    out["points"] = judge(out, pages)
    return out


def hit(pages, rx, kinds=None):
    order = sorted(pages.items(), key=lambda kv: 0 if kinds and kv[1][0] in kinds else 1)
    for url, (kind, page) in order:
        m = rx.search(page.text)
        if m:
            return {"url": url, "quote": quote(page.text, m)}
    return None


def verdict(status, evidence, **more):
    return dict(status=status, evidence=evidence, **more)


def judge(a, pages):
    pts, kinds = {}, {k for k, _ in pages.values()}
    unread = {urllib.parse.urlsplit(b["url"]).hostname for b in a["not_read"]}
    has_docs = bool(kinds & {"docs", "limits", "errors", "login"}) or a["openapi"]

    # 1. limits
    lim, retry = hit(pages, LIMIT_RE, ("limits",)), hit(pages, RETRY_RE, ("limits", "errors"))
    seen = {k: v for e in a["errors"].values() for k, v in e["limit_headers"].items()}
    parts = [f'Limit found: "{lim["quote"]}"' if lim else "No limit as a number on the pages I read.",
             "Your docs name the header that says when to come back." if retry else
             "Your API sends " + ", ".join(sorted(seen)) + "." if seen else "Nothing tells the agent when to come back."]
    if not lim:
        sent = next((v for k, v in seen.items() if re.search(r"\bq=\d|^\d+$", v) and re.search(r"policy|limit$", k)), None)
        if sent:
            lim, parts[0] = {"url": "response header", "quote": sent}, f"Your API sends its limit with every answer: {sent}."
    sure = bool(seen) or bool(lim and retry and all(pages.get(x["url"], ("",))[0] in ("limits", "pricing", "errors") for x in (lim, retry)))
    more = hit(pages, MORE_RE, ("limits", "pricing"))
    if lim and sure and not more:
        parts.append("I didn't see how a customer buys more without a call.")
    s = "pass" if lim and sure and more else "fix" if "limits" in kinds and lim and not retry and not seen else "check"
    pts["1"] = verdict(s, " ".join(parts), limit=lim, retry=retry, more=more, headers=seen)

    # 2. outages
    st = a["status_page"]
    if not st:
        tried_hosts = {urllib.parse.urlsplit(u).hostname for u in a["status_tried"]}
        pts["2"] = verdict("check" if tried_hosts & unread else "fix",
                           "I couldn't open your status page." if tried_hosts & unread and len(tried_hosts) == 1 else "No status page found from your site.")
    elif not st["feed"]:
        pts["2"] = verdict("check", f"Status page at {st['url']}. I found no JSON feed an agent can read.")
    else:
        big = [o for o in st["outages"] if o["impact"] in ("major", "critical")]
        worst = max(big, key=lambda o: o["silence"], default=None)
        if worst and worst["silence"] > SILENCE_OK:
            pts["2"] = verdict("fix", f"On {day(worst['day'])} you were down {span(worst['minutes'])} and said nothing for {span(worst['silence'])}, from {worst['silent_from']}.")
        elif worst:
            pts["2"] = verdict("pass", f"{len(big)} major {'outage' if len(big) == 1 else 'outages'} in 180 days. Longest silence {span(worst['silence'])}.")
        else:
            pts["2"] = verdict("check", "Status page with a feed agents can read. No major outage posted in 180 days. That proves nothing by itself: when was your last real one, and is it there?")

    # 3. errors
    nk, wa = a["errors"].get("no_key"), a["errors"].get("wrong_address")
    bad = []
    for label, e in (("No key", nk), ("Wrong address", wa)):
        if not e or not e["status"] or e["status"] < 400:
            continue
        if e["html"]:
            bad.append(f"{label}: your API answers {e['status']} with a web page.")
        elif not e["message"]:
            bad.append(f"{label}: your API answers {e['status']} with nothing in it.")
        elif not e["next_step"]:
            bad.append(f'{label}: "{e["message"][:120]}" and no next step.')
    if bad:
        pts["3"] = verdict("fix", " ".join(bad))
    elif nk and nk["status"] in (401, 403):
        pts["3"] = verdict("check", f'The two I tried say what to do next. No key: "{nk["message"][:120]}" Now read the others: expired key, limit, bad input, outage.')
    else:
        pts["3"] = verdict("check", "I didn't get an error from your API. Run it again with --api and one real address.")

    # 4. login
    keys, scope = hit(pages, KEYS_RE, ("login",)), hit(pages, SCOPE_RE, ("login",))
    if a["login"]:
        pts["4"] = verdict("pass", "An agent can find how to log in by itself: " + ", ".join(sorted(a["login"].values())) + ".")
    elif keys:
        pts["4"] = verdict("check", f'You have keys or tokens: "{keys["quote"]}" ' + ("Scopes are mentioned. " if scope else "I saw no scopes. ")
                           + "Check that an agent can get its own key, with its own limits.")
    else:
        pts["4"] = verdict("check" if has_docs else "fix", "I found no key, token or agent login on the pages I read.")

    # 5. API against app
    o = a["openapi"]
    if o:
        m = o["by_method"]
        writes = o["operations"] - m.get("get", 0)
        pts["5"] = verdict("check", f"{o['operations']} API actions: {m.get('get', 0)} read, {writes} write. Compare them with what your app can do.")
    elif has_docs:
        pts["5"] = verdict("check", "I found docs and no OpenAPI file. Compare your app with your API by hand.")
    else:
        pts["5"] = verdict("fix", "I found no API or docs from your site.")

    # 6. price and way out
    price = next(({"url": u, "quote": quote(p.text, m)} for u, (k, p) in pages.items() if k == "pricing" for m in [MONEY.search(p.text)] if m), None)
    export = hit(pages, EXPORT_RE, ("export",)) or ({"url": o["url"], "quote": o["exports"][0]} if o and o["exports"] else None)
    notice = next(({"url": u, "quote": clean(m.group(0))} for u, (k, p) in pages.items() if k == "terms"
                   for m in NOTICE_RE.finditer(p.text) if PRICE_CHANGE.search(m.group(0)) and not LATE.search(m.group(0))), None)
    have = [n for n, v in (("your price", price), ("how to export", export), ("how early you warn about a price rise", notice)) if v]
    miss = [n for n, v in (("your price", price), ("how to export", export), ("how early you warn about a price rise", notice)) if not v]
    s = "pass" if not miss else "fix" if ("pricing" in kinds and not price) else "check"
    pts["6"] = verdict(s, (f"An agent can find {join(have)}. " if have else "") + (f"I didn't find {join(miss)}." if miss else ""),
                       price=price, export=export, notice=notice)

    pts["7"] = verdict("check", "Only you can see this. Export your usage and run the usage command.")
    for p in pts.values():
        p["evidence"] = clean(p["evidence"])
    return pts


def join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


# ---------------------------------------------------------------- usage (offline)

COLUMNS = {
    "account": ("account", "account_id", "customer", "customer_id", "org", "org_id", "workspace", "workspace_id", "tenant", "team_id"),
    "at": ("at", "date", "time", "timestamp", "created_at", "day", "ts"),
    "via": ("via", "source", "caller", "client", "user_agent", "actor", "actor_type"),
    "feature": ("feature", "event", "action", "endpoint", "tool", "job", "path"),
    "status": ("status", "status_code", "code", "http_status"),
    "calls": ("calls", "count", "requests", "n"),
}
AGENT = re.compile(r"\bagent|\bmcp\b|claude|chatgpt|openai|gpt|cursor|codex|copilot|gemini|perplexity|langchain|\bbot\b|\bai\b", re.I)


def find_columns(header, wanted):
    low = {h.strip().lower().lstrip("\ufeff"): h for h in header or []}
    return {k: next((low[n] for n in names if n in low), None) for k, names in wanted.items()}


def to_day(s):
    s = (s or "").strip()
    if re.fullmatch(r"\d{10}(?:\d{3})?", s):
        return datetime.datetime.fromtimestamp(int(s[:10]), datetime.timezone.utc).date()
    try:
        return datetime.date.fromisoformat(s[:10])
    except ValueError:
        return None


def usage(path, paid=None, today=None):
    days, feats, agent_days = collections.defaultdict(collections.Counter), collections.defaultdict(lambda: collections.defaultdict(set)), collections.defaultdict(collections.Counter)
    walls, skipped, total = collections.defaultdict(collections.Counter), 0, collections.Counter()
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        rows = csv.DictReader(f)
        col = find_columns(rows.fieldnames, COLUMNS)
        if not col["account"] or not col["at"]:
            raise SystemExit(f"{path} needs a column for the account and one for the date. I read: {', '.join(rows.fieldnames or ['nothing'])}")
        for r in rows:
            d, acc = to_day(r.get(col["at"])), clean(r.get(col["account"]))
            if not d or not acc:
                skipped += 1
                continue
            try:
                n = max(0, int(float(r.get(col["calls"]) or 1))) if col["calls"] else 1
            except ValueError:
                n = 1
            days[acc][d] += n
            if col["via"] and AGENT.search(r.get(col["via"]) or ""):
                agent_days[acc][d] += n
            if col["feature"] and r.get(col["feature"]):
                feats[acc][clean(r[col["feature"]])].add(d)
            if col["status"] and str(r.get(col["status"]) or "").strip() == "429":
                walls[acc][d] += n
    if not days:
        raise SystemExit(f"No usable rows in {path}. Dates must look like 2026-12-28.")
    newest = max(max(c) for c in days.values())
    today = today or newest
    ago = lambda n: today - datetime.timedelta(days=n)  # noqa: E731
    between = lambda c, a, b: sum(v for d, v in c.items() if a < d <= b)  # noqa: E731
    money = {}
    if paid:
        with open(paid, newline="", encoding="utf-8-sig", errors="replace") as f:
            rows = csv.DictReader(f)
            pc = find_columns(rows.fieldnames, {"account": COLUMNS["account"], "amount": ("amount", "mrr", "monthly", "price", "paid", "revenue")})
            if not pc["account"] or not pc["amount"]:
                raise SystemExit(f"{paid} needs a column for the account and one for the monthly amount.")
            for r in rows:
                try:
                    v = float(re.sub(r"[^\d.]", "", r.get(pc["amount"]) or "") or 0)
                except ValueError:
                    continue
                if v > 0:
                    money[clean(r.get(pc["account"]))] = v
    split = bool(col["via"])
    base = agent_days if split else days
    quiet, fading = [], []
    for acc, c in base.items():
        before, last = between(c, ago(60), ago(QUIET_DAYS)), between(c, ago(QUIET_DAYS), today)
        weekly = before / ((60 - QUIET_DAYS) / 7)
        if before and not last:
            people = between(days[acc], ago(QUIET_DAYS), today) if split else 0
            quiet.append({"account": acc, "last": max(d for d in c if d <= today).isoformat(), "before": round(weekly, 1), "people_still_in": people > 0, "pays": money.get(acc)})
        elif weekly >= 5 and last / (QUIET_DAYS / 7) < weekly / 2:
            fading.append({"account": acc, "before": round(weekly), "now": round(last / (QUIET_DAYS / 7)), "pays": money.get(acc)})
    unused = [{"account": a, "pays": v, "last": max(days[a]).isoformat() if a in days else None}
              for a, v in money.items() if a not in days or between(days[a], ago(90), today) == 0]
    span_days = (today - min(min(c) for c in days.values())).days
    one = []
    if col["feature"]:
        for acc, fs in feats.items():
            live = [f for f, ds in fs.items() if any(d > ago(30) for d in ds)]
            if len(live) == 1:
                one.append({"account": acc, "job": live[0], "pays": money.get(acc)})
    share = None
    if split:
        for c in days.values():
            total["all"] += between(c, ago(30), today)
        for c in agent_days.values():
            total["agent"] += between(c, ago(30), today)
        share = round(100 * total["agent"] / total["all"]) if total["all"] else None
    for q in quiet:
        q["last_action"] = max(((max(ds), f) for f, ds in feats[q["account"]].items()), default=(None, None))[1] if not q["people_still_in"] else None
    rank = lambda rows: sorted(rows, key=lambda r: -(r.get("pays") or 0))  # noqa: E731
    return {"date": today.isoformat(), "columns": {k: v for k, v in col.items() if v}, "accounts": len(days), "skipped_rows": skipped, "days_covered": span_days, "agents_split": split,
            "agent_share_30d": share, "quiet": rank(quiet), "fading": rank(fading), "unused": rank(unused) if span_days >= 89 else [],
            "unused_needs_90_days": bool(money) and span_days < 89, "one_job": rank(one),
            "hit_limit": sorted(({"account": a, "times": n, "first": min(d for d in c if d > ago(60)).isoformat(), "last": max(c).isoformat(), "pays": money.get(a)}
                                 for a, c in walls.items() for n in [between(c, ago(60), today)] if n), key=lambda x: -x["times"])[:20]}


def judge_usage(u):
    if not u["agents_split"]:
        return verdict("fix", "Your data doesn't say if an agent or a person called. Save that first.")
    lost = [r["account"] for r in u["quiet"]]
    if lost:
        n = len(lost)
        return verdict("fix", f"{n} {'account' if n == 1 else 'accounts'} had an agent calling and it stopped: {join(lost[:4]) if n <= 4 else ', '.join(lost[:4]) + ' and more'}.")
    return verdict("pass", f"Every agent that called in the last 60 days also called in the last {QUIET_DAYS}.")


# ---------------------------------------------------------------- report

def day(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def later(iso):
    """The same day next month."""
    d = datetime.date.fromisoformat(iso)
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    last = (datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(y, m, min(d.day, last)).isoformat()


def cash(v):
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


def renewals(folder):
    """Read the saved answers of the renewal test: DECISION, REASON, FACT, PAGE, MOVE TO."""
    rows, bad = [], []
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if not f.endswith(".md"):
                continue
            with open(os.path.join(folder, f), encoding="utf-8", errors="replace") as h:
                text = h.read()
            text = re.sub(r"(?m)^\s*(?:\d+[.)]|[-*>])\s+", "", text)  # some agents number the 5 lines
            got = {k.lower().replace(" ", "_"): clean(v) for k, v in re.findall(r"(?m)^[*\s]*(DECISION|REASON|FACT|PAGE|MOVE TO)[*]*:[* ]*(.+)$", text)}
            d = re.match(r"(stay|leave|cut back|cut)\b(?!\s*(?:,|or\b))", got.get("decision", ""), re.I)
            if d:
                rows.append(dict(got, decision=d.group(1).lower().split()[0], file=f))
            else:
                bad.append(f)
    return rows, bad


def merge(a, findings, use, renew, notes):
    pts = {k: dict(v) for k, v in a["points"].items()}
    if use:
        pts["7"] = judge_usage(use)
    for k, v in (findings.get("points") or {}).items():
        if k not in pts or not isinstance(v, dict):
            continue
        s, ev = v.get("status") or pts[k]["status"], clean(v.get("evidence"))
        if not v.get("status") and not ev:  # only a fix: keep what the script found
            ev = pts[k]["evidence"]
        if s not in STATUSES:
            notes.append(f"Point {k}: unknown status {s!r}, ignored.")
            continue
        if s != "check" and not ev:
            notes.append(f"Point {k}: {s} without evidence, ignored.")
            continue
        pts[k].update({x: y for x, y in (("status", s), ("evidence", ev), ("fix", clean(v.get("fix")))) if y})
    return pts


def lines(first, text, width=46):
    return textwrap.wrap(text, width, initial_indent=first, subsequent_indent=" " * len(first)) or [first]


def build(folder):
    def load(name, default):
        p = os.path.join(folder, name)
        if not os.path.exists(p):
            return default
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except ValueError as e:
            raise SystemExit(f"{p} is not valid JSON: {e}")
    a = load("audit.json", None)
    if not a:
        raise SystemExit("Run the audit first.")
    fi, use, notes = load("findings.json", {}), load("usage.json", None), []
    renew, bad = renewals(os.path.join(folder, "renewal"))
    notes += [f"renewal/{b}: no DECISION line, not counted." for b in bad]
    if not renew:
        notes.append("The renewal test wasn't run." + (" Paste renewal-prompt.txt in 3 new chats and save the answers in renewal/." if os.path.exists(os.path.join(folder, "renewal-prompt.txt")) else ""))
    if not use:
        notes.append("No usage file, so this can't say which customers are at risk.")
    if len(fi.get("fix_first") or []) > 3:
        notes.append("fix_first keeps 3. The rest were left out.")
    pts = merge(a, fi, use, renew, notes)
    files = []
    for d, _, names in os.walk(os.path.join(folder, "fixes")):
        files += [os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/") for n in names]
    gaps = {}
    for f in files:
        with open(os.path.join(folder, f), encoding="utf-8", errors="replace") as h:
            n = h.read().count("ASK THE OWNER")
        if n:
            gaps[f] = n
    inside = json.dumps(fi, ensure_ascii=False).count("ASK THE OWNER")
    if inside:
        notes.append(f"{inside} {'gap' if inside == 1 else 'gaps'} for you to fill in this report. Search for ASK THE OWNER.")
    if gaps:
        n = sum(gaps.values())
        notes.append(f"{n} {'gap' if n == 1 else 'gaps'} for you to fill in {len(gaps)} {'file' if len(gaps) == 1 else 'files'}. Search for ASK THE OWNER in fixes/.")
    return {"site": clean(fi.get("product")) or a["site"], "label": clean(fi.get("label")), "date": a["date"], "points": pts, "fix_first": (fi.get("fix_first") or [])[:3],
            "outages": (a["status_page"] or {}).get("outages") or [], "renewal": renew, "gaps": fi.get("gaps") or [],
            "errors": fi.get("errors") or [], "next": later(a["date"]), "usage": use, "files": sorted(files), "open_gaps": bool(gaps), "notes": notes}


def sections(r):
    """The report as (title, intro, table header, rows). Text, Markdown and HTML all use it."""
    out = []
    if r["renewal"]:
        n = len(r["renewal"])
        c = collections.Counter(x["decision"] for x in r["renewal"])
        words = {"leave": "leave you", "cut": "cut you back", "stay": "stay"}
        intro = f"{n} fresh {'agent' if n == 1 else 'agents'} read your public pages and decided the renewal. " + join([f"{c[k]} would {words[k]}" for k in ("leave", "cut", "stay") if c[k]]) + ". A test, not a forecast."
        out.append(("Would an agent renew you?", intro, ["Decision", "Because", "The line that decided it", "Would move to"],
                    [[words[x["decision"]].capitalize(), x.get("reason", ""), x.get("fact", ""), x.get("move_to", "")] for x in r["renewal"]]))
    big = [o for o in r["outages"] if o["impact"] in ("major", "critical")] or r["outages"]
    if big:
        rows = sorted(big, key=lambda o: -o["silence"])[:5]
        out.append(("Your outages, as an agent saw them", "From your own status page, last 180 days. Longest silence first.", ["Day", "What", "Lasted", "Longest silence"],
                    [[day(o["day"]), o["name"], span(o["minutes"]) + (", still open" if o["open"] else ""), span(o["silence"])] for o in rows]))
    if r["gaps"]:
        out.append(("Your app does it, your API doesn't", "", ["Job", "In the API", "Build this"], [[clean(g.get("job")), clean(g.get("api")), clean(g.get("fix"))] for g in r["gaps"] if isinstance(g, dict)]))
    if r["errors"]:
        out.append(("Your errors, rewritten", "", ["When", "Now", "Better"], [[clean(g.get("when")), clean(g.get("now")), clean(g.get("better"))] for g in r["errors"] if isinstance(g, dict)]))
    u = r["usage"]
    if u:
        pays = lambda x: cash(x["pays"]) + " a month" if x.get("pays") else ""  # noqa: E731
        head = f"{u['accounts']} accounts, up to {day(u['date'])}."
        if u["agent_share_30d"] is not None:
            head += f" Agents made {u['agent_share_30d']}% of calls in the last 30 days."
        seen = {}  # one row for each account, most urgent signal first
        for rank, key, say in (
                (0, "quiet", lambda x: ("Its agent stopped" if u["agents_split"] else "Stopped calling") + f" on {day(x['last'])}" + (", people still use it" if x["people_still_in"] else "")),
                (1, "unused", lambda x: "Pays, no use in 90 days"),
                (2, "hit_limit", lambda x: f"Hit your limit {x['times']:,} {'time' if x['times'] == 1 else 'times'}, " + (f"on {day(x['last'])}" if x["first"] == x["last"] else f"{day(x['first'])} to {day(x['last'])}")),
                (2, "fading", lambda x: f"From {x['before']} calls a week to {x['now']}"),
                (3, "one_job", lambda x: f"Uses you for one job: {x['job']}")):
            for x in u[key]:
                seen.setdefault(x["account"], (rank, x, []))[2].append(say(x))
        rows = [[name, ". ".join(w), pays(x)] for name, (rank, x, w) in sorted(seen.items(), key=lambda kv: (kv[1][0], -(kv[1][1].get("pays") or 0)))][:15]
        if u["unused_needs_90_days"]:
            head += f" Your file covers {u['days_covered']} days. I need 90 to say who pays and doesn't use it."
        out.append(("Write to these accounts first", head, ["Account", "What happened", "Pays"], rows))
    if r["files"]:
        out.append(("Your files", "Drafts. Fill the gaps, then use them." if r["open_gaps"] else "Ready to paste.", ["File"], [[f] for f in r["files"]]))
    return out


def headline(r):
    """Reasons to leave, not a score: the score out of 7 belongs to the buying side."""
    n, left = (sum(p["status"] == s for p in r["points"].values()) for s in ("fix", "check"))
    return f"An agent has {n or 'no'} {'reason' if n == 1 else 'reasons'} to leave you" + (f", {left} still to check" if left else "")


def to_text(r):
    who = r["site"] + (f" ({r['label']})" if r["label"] else "")
    out = [f"WOULD AI AGENTS DROP {who.upper()}?", headline(r), ""]
    out += [f"{k}  {POINTS[int(k)]:<39}{WORDS[p['status']]}" for k, p in sorted(r["points"].items())]
    if r["fix_first"]:
        out += ["", "FIX FIRST"]
        for i, f in enumerate(r["fix_first"], 1):
            out += lines(f"{i}  ", clean(f.get("title")))
    plain = {"What", "Because", "What happened", "Pays", "File"}  # clear without a label
    for title, intro, head, rows in sections(r):
        out += ["", title.upper()] + (textwrap.wrap(intro, 46) if intro else [])
        for row in rows:
            out += lines("- ", row[0])
            for h, c in zip(head[1:], row[1:]):
                if c:
                    out += lines("    ", c if h in plain else f"{h}: {c}")
    if r["notes"]:
        out += ["", "NOTES"] + [x for n in r["notes"] for x in lines("- ", n)]
    out += ["", f"Run it again on {day(r['next'])}."]
    return "\n".join(out) + "\n"


def to_markdown(r):
    cell = lambda s: str(s).replace("|", "\\|").replace("<", "&lt;")  # noqa: E731
    who = r["site"] + (f" ({r['label']})" if r["label"] else "")
    out = [f"# Would AI agents drop {who}?", "", f"**{headline(r)}.** {day(r['date'])} {r['date'][:4]}", "",
           "| | Why an agent leaves | You | What I saw |", "|---|---|---|---|"]
    out += [f"| {k} | {POINTS[int(k)]} | {WORDS[p['status']]} | {cell(p['evidence'])}" + (f" **{cell(p['fix'])}**" if p.get("fix") else "") + " |" for k, p in sorted(r["points"].items())]
    if r["fix_first"]:
        out += ["", "## Fix first", ""] + [f"{i}. **{cell(clean(f.get('title')))}** {cell(clean(f.get('why')))}".rstrip() for i, f in enumerate(r["fix_first"], 1)]
    for title, intro, head, rows in sections(r):
        out += ["", f"## {title}", ""] + ([cell(intro), ""] if intro else [])
        if title == "Your files":
            out += [f"- [{x[0]}]({x[0]})" for x in rows]
        elif rows:
            out += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(cell(c) for c in x) + " |" for x in rows]
    if r["notes"]:
        out += ["", "## Notes", ""] + [f"- {cell(n)}" for n in r["notes"]]
    out += ["", f"Run it again on {day(r['next'])}."]
    return "\n".join(out) + "\n"


CSS = """:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;background:#f4f4f2;color:#141414;font:17px/1.5 -apple-system,"SF Pro Text",Inter,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:48px 20px 80px}h1{font-size:34px;line-height:1.15;letter-spacing:-.02em;margin:0 0 6px;font-weight:600}h2{font-size:22px;letter-spacing:-.01em;margin:44px 0 6px;font-weight:600}
.sub{color:#14161f;margin:0 0 26px}.next{margin:26px 0 0}.card{background:#fff;border:1px solid #e3e3df;overflow-x:auto}.p{display:grid;grid-template-columns:28px 1fr 74px;gap:12px;padding:16px 18px;border-top:1px solid #ececE8}
.p:first-child{border:0}.p b{font-weight:600}.p span.e{display:block;color:#14161f;font-size:15px;overflow-wrap:anywhere}.p i{font-style:normal;color:#14161f}.t{font-size:13px;font-weight:600;text-align:right}
.pass{color:#187a3c}.fix{color:#c8261b}.check{color:#14161f}ol{margin:8px 0;padding-left:24px}li{margin:6px 0}table{border-collapse:collapse;width:100%;font-size:15px;min-width:480px}th{font-weight:600;color:#14161f;font-size:13px}
th,td{text-align:left;padding:11px 18px;vertical-align:top;border-top:1px solid #ececE8;overflow-wrap:break-word}td:first-child{min-width:120px}tr:first-child th{border:0}a{color:inherit}footer{margin-top:48px;color:#14161f;font-size:14px}
@media(max-width:560px){.p{grid-template-columns:20px 1fr}.t{grid-column:2;text-align:left}h1{font-size:28px}}
:root{color-scheme:light}body{background:#e6cfba linear-gradient(180deg,#344b9e 150px,#8f94bd 620px,#e6cfba 1100px) no-repeat;color:#14161f;padding:0 16px;font-family:"SF Pro Text",-apple-system,BlinkMacSystemFont,Inter,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
h1,h2,h3{font-family:"SF Pro Display",-apple-system,BlinkMacSystemFont,Inter,"Segoe UI",sans-serif}main{background:#fff;position:relative;max-width:900px;margin:136px auto 64px;padding:48px 52px}a{color:#2b3ae6}
.bot{position:absolute;left:36px;top:-97px;width:104px;height:104px;transform:rotate(-4deg)}.card{border:0;border-top:1px solid #dfe2ee}.p,th,td{padding-left:0}
@media(max-width:600px){body{padding:0 10px}main{margin-top:108px;padding:30px 20px}.bot{left:16px;top:-78px;width:84px;height:84px}}
@media print{body{background:#fff}.bot{display:none}main{margin:0;padding:0}}
"""
BOT = '''<svg class=bot viewBox="0 0 18 18" aria-hidden=true><defs><linearGradient id=g x1=".2" x2=".75" y2="1"><stop stop-color="#b28bff"/><stop offset=".52" stop-color="#8c52f1"/><stop offset="1" stop-color="#6436be"/></linearGradient></defs><g fill="url(#g)"><rect x="3.45" y="1.1" width="11.1" height="15.9" rx="2.8"/><rect x="7.5" y="12" width="3" height="5.1" rx="1" fill="#371381" opacity=".46"/></g><g fill="#15131c"><circle cx="6.8" cy="6.1" r="1.29"/><circle cx="11.2" cy="6.1" r="1.29"/></g></svg>'''


def to_html(r):
    e = lambda s: html.escape(str(s))  # noqa: E731
    who = r["site"] + (f" ({r['label']})" if r["label"] else "")
    out = [f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Would AI agents drop {e(who)}?</title><style>{CSS}</style><main>{BOT}",
           f"<h1>Would AI agents drop {e(who)}?</h1><p class=sub>{headline(r)}. {day(r['date'])} {r['date'][:4]}</p><div class=card>"]
    for k, p in sorted(r["points"].items()):
        fix = f"<span class=e><b>{e(p['fix'])}</b></span>" if p.get("fix") else ""
        out.append(f"<div class=p><i>{k}</i><div><b>{e(POINTS[int(k)])}</b><span class=e>{e(p['evidence'])}</span>{fix}</div><div class='t {p['status']}'>{WORDS[p['status']]}</div></div>")
    out.append("</div>")
    if r["fix_first"]:
        out.append("<h2>Fix first</h2><ol>" + "".join(f"<li><b>{e(clean(f.get('title')))}</b> {e(clean(f.get('why')))}</li>" for f in r["fix_first"]) + "</ol>")
    for title, intro, head, rows in sections(r):
        out.append(f"<h2>{e(title)}</h2>" + (f"<p class=sub>{e(intro)}</p>" if intro else ""))
        if title == "Your files":
            out.append("<ul>" + "".join(f"<li><a href='{e(urllib.parse.quote(x[0]))}'>{e(x[0])}</a></li>" for x in rows) + "</ul>")
        elif rows:
            out.append("<div class=card><table><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in x) + "</tr>" for x in rows) + "</table></div>")
    if r["notes"]:
        out.append("<h2>Notes</h2><ul>" + "".join(f"<li>{e(n)}</li>" for n in r["notes"]) + "</ul>")
    out.append(f"<p class=next>Run it again on {day(r['next'])}.</p>")
    out.append("<footer>Made with agentic-seo, free and open source by <a href='https://github.com/agentictray'>Traiano</a>. It shows reasons an agent could leave. It can't tell you who will.</footer></main></html>")
    return "\n".join(out)


def save(folder, name, text):
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser(prog="software.py", description="Check if AI agents have a reason to drop your product.")
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="read the public site, docs, status page and API errors")
    a.add_argument("site")
    a.add_argument("--api", help="one real API address that needs a key, asked once without a key")
    a.add_argument("--docs", action="append", default=[])
    a.add_argument("--status")
    a.add_argument("--page", action="append", default=[], help="another page to read, such as the export help page")
    u = sub.add_parser("usage", help="find accounts whose agents went quiet, offline")
    u.add_argument("events")
    u.add_argument("--paid", help="CSV with account and monthly amount")
    u.add_argument("--today", type=datetime.date.fromisoformat, help="default: the newest date in the file")
    r = sub.add_parser("report", help="merge everything and write the report")
    for p in (a, u, r):
        p.add_argument("--out", default=FOLDER)
    x = ap.parse_args(argv)
    if x.cmd == "audit":
        data = audit(x.site, x.api, x.docs, x.status, x.page, log=lambda s: print(s, file=sys.stderr))
        path = save(x.out, "audit.json", json.dumps(data, indent=2, ensure_ascii=False))
        for k, p in data["points"].items():
            print(f"{k}  {POINTS[int(k)]:<39}{WORDS[p['status']]}")
            print("\n".join(textwrap.wrap(p["evidence"], 90, initial_indent="   ", subsequent_indent="   ")))
        for b in data["not_read"]:
            print(f"Not read: {b['url']} ({b['error']})")
        print(f"\n{data['requests']} requests. Saved {path}. A CHECK needs your eyes, open the pages.")
    elif x.cmd == "usage":
        data = usage(x.events, x.paid, x.today)
        path = save(x.out, "usage.json", json.dumps(data, indent=2, ensure_ascii=False))
        v = judge_usage(data)
        print(f"{WORDS[v['status']]}  {v['evidence']}")
        for k in ("quiet", "fading", "unused", "hit_limit", "one_job"):
            print(f"{k:<10}{len(data[k])}")
        if data["skipped_rows"]:
            print(f"{data['skipped_rows']} rows had no account or no readable date and were skipped.")
        print(f"Saved {path}")
    else:
        data = build(x.out)
        save(x.out, "report.md", to_markdown(data))
        page = save(x.out, "report.html", to_html(data))
        save(x.out, "summary.json", json.dumps({"line": headline(data) + ".", "date": data["date"], "site": data["site"],
             "reasons": [POINTS[int(k)] for k, p in sorted(data["points"].items()) if p["status"] == "fix"]}, indent=2, ensure_ascii=False))
        print(to_text(data))
        print(f"Report: {page}")


if __name__ == "__main__":
    main()
