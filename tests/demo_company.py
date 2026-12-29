"""Pipewren, an example CRM, served on this computer. "before" has real problems built in, "after" has them fixed.

  python3 tests/demo_company.py before 8411
"""
import datetime
import http.server
import json
import sys
import threading

DAY = datetime.date(2026, 12, 28)


def page(title, body):
    nav = "".join(f'<a href="{u}">{t}</a> ' for u, t in (("/pricing", "Pricing"), ("/features", "Features"), ("/docs", "Docs"), ("/status", "Status"), ("/terms", "Terms")))
    return f"<!doctype html><html lang=en><head><meta charset=utf-8><title>{title} | Pipewren</title></head><body><nav><a href='/'>Pipewren</a> {nav}</nav><main><h1>{title}</h1>{body}</main></body></html>"


JOBS = ["Add and edit contacts", "Search contacts", "Create deals", "Move a deal to the next stage", "Log calls and notes", "Merge duplicate contacts",
        "Edit many contacts at once", "Build a report", "Send an email sequence", "Assign a deal to a teammate"]


def spec(after):
    ops = {"/contacts": {"get": "List contacts", "post": "Create a contact"}, "/contacts/{id}": {"get": "Get a contact", "patch": "Edit a contact"},
           "/contacts/search": {"get": "Search contacts"}, "/deals": {"get": "List deals", "post": "Create a deal"},
           "/deals/{id}": {"get": "Get a deal", "patch": "Edit a deal: stage and owner"}, "/notes": {"get": "List notes", "post": "Log a call or note"}}
    if after:
        ops.update({"/contacts/merge": {"post": "Merge duplicate contacts"}, "/contacts/bulk": {"post": "Edit up to 5,000 contacts at once"},
                    "/reports/run": {"post": "Run a report"}, "/sequences": {"get": "List sequences", "post": "Start an email sequence"}, "/export": {"get": "Export everything as CSV and JSON"}})
    return {"openapi": "3.1.0", "info": {"title": "Pipewren API", "version": "1"}, "servers": [{"url": "/api/v1"}], "security": [{"key": []}],
            "paths": {p: {m: {"summary": t, "responses": {"200": {}, **({"429": {}} if after else {})}} for m, t in ms.items()} for p, ms in ops.items()}}


def incidents(after, today):
    def at(days, h, m):
        return datetime.datetime.combine(today - datetime.timedelta(days=days), datetime.time(h, m)).strftime("%Y-%m-%dT%H:%M:00.000Z")

    def one(name, impact, days, posts):
        return {"name": name, "impact": impact, "status": "resolved", "started_at": at(days, *posts[0][0]), "created_at": at(days, *posts[0][0]), "resolved_at": at(days, *posts[-1][0]),
                "incident_updates": [{"status": s, "body": b, "created_at": at(days, *t), "display_at": at(days, *t)} for t, s, b in posts]}
    if after:
        steps = [((9, 5), "investigating", "The API is down. Export works.")] + [((9 + (5 + 30 * i) // 60, (5 + 30 * i) % 60), "identified", "Still working on it.") for i in range(1, 4)]
        rows = [one("API down", "critical", 6, steps + [((11, 0), "resolved", "Fixed.")])]
    else:
        rows = [one("Slow search", "minor", 26, [((14, 0), "investigating", "Search is slow."), ((14, 40), "resolved", "Fixed.")]),
                one("API errors", "critical", 49, [((8, 10), "investigating", "We are looking into errors."), ((13, 52), "monitoring", "A fix is in place."), ((14, 20), "resolved", "Resolved.")])]
    return {"page": {"name": "Pipewren"}, "incidents": rows}


def routes(kind, today=DAY):
    after = kind == "after"
    r = {
        "/": page("The CRM your sales agents can run", "<p>Pipewren keeps your contacts, deals and follow-ups in one place.</p>"),
        "/features": page("What you can do", "<ul>" + "".join(f"<li>{j}</li>" for j in JOBS) + "</ul>"),
        "/status": page("Status", "<p>All systems normal.</p>"),
        "/openapi.json": spec(after),
        "/api/v2/incidents.json": incidents(after, today),
        "/docs": page("Developer docs", '<p>Everything you need to build on Pipewren.</p><a href="/docs/authentication">Authentication</a> <a href="/docs/rate-limits">Rate limits</a> '
                      '<a href="/openapi.json">OpenAPI file</a>' + (' <a href="/docs/errors">Errors</a> <a href="/docs/export">Export your data</a>' if after else "")),
    }
    if after:
        r.update({
            "/pricing": page("Pricing", "<p>Team: $400 a month, 10 people, 600 API calls a minute.</p><p>Need more? $20 for each 100,000 extra calls. Turn it on in Settings.</p><p>Company: $900 a month, 50 people, 3,000 API calls a minute.</p>"),
            "/docs/rate-limits": page("Rate limits", "<p>600 calls per minute for each key. Over it we answer 429 with a Retry-After header. $20 for each 100,000 extra calls.</p>"),
            "/docs/authentication": page("Authentication", "<p>Every agent gets its own API key with scopes, such as contacts:read. Or connect our MCP server: your user clicks yes once.</p>"),
            "/docs/errors": page("Errors", "<p>429: Limit of 600 calls a minute reached. Call GET /contacts again in 40 seconds.</p><p>401 expired: This key expired. Ask your user to renew it at /settings/keys, then call again.</p>"),
            "/docs/export": page("Leaving", "<p>Export all your data as CSV and JSON with GET /export. 100,000 contacts take about 5 minutes. We delete your data after 30 days.</p>"),
            "/terms": page("Terms", "<p>We tell you 60 days before we change your price. You can cancel any month.</p>"),
            "/.well-known/oauth-protected-resource": {"resource": "/mcp", "authorization_servers": ["/"], "scopes_supported": ["contacts:read", "contacts:write"]},
        })
    else:
        r.update({
            "/pricing": page("Pricing", "<p>Team: $400 a month, 10 people.</p><p>Enterprise: contact sales.</p>"),
            "/docs/rate-limits": page("Rate limits", "<p>Each workspace can make 100 requests per minute and 5,000 requests per day. When you reach the limit, requests fail until the window resets. To raise your limit, contact your account manager.</p>"),
            "/docs/authentication": page("Authentication", "<p>Create an API key in Settings. Each workspace has one key. It has full access. Keys expire after 90 days. Enter the code we text you to renew it.</p>"),
            "/terms": page("Terms", "<p>We may change our fees at any time. Subscriptions renew every year unless you cancel in writing 90 days before the renewal date.</p>"),
        })
    return r


def handler(kind, today=DAY, log=None):
    table = routes(kind, today)
    after = kind == "after"

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype, extra=()):
            raw = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if log is not None:
                log.append((self.command, self.path, dict(self.headers)))
            path = self.path.split("?")[0]
            hit = table.get(path)
            if hit is not None:
                return self.send(200, json.dumps(hit) if isinstance(hit, dict) else hit, "application/json" if isinstance(hit, dict) else "text/html; charset=utf-8")
            if path.startswith("/api/v1/"):
                known = path[7:] in table["/openapi.json"]["paths"]
                limit = [("RateLimit-Policy", '"minute";q=600;w=60'), ("RateLimit", '"minute";a=599;w=60')] if after else []
                if known and after:
                    return self.send(401, json.dumps({"error": "no_key", "message": "No key in this request. Send it as Authorization: Bearer <key>. No key yet? Ask your user to create one at /settings/keys."}), "application/json", limit)
                if known:
                    return self.send(401, json.dumps({"error": "Invalid credentials"}), "application/json")
                if after:
                    return self.send(404, json.dumps({"error": "not_found", "message": "No such address. See every address at /openapi.json"}), "application/json", limit)
            self.send(404, page("Page not found", "<p>Oops.</p>"), "text/html; charset=utf-8")
    return H


def serve(kind, port=0, today=DAY, log=None):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler(kind, today, log))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


if __name__ == "__main__":
    s, url = serve(sys.argv[1] if len(sys.argv) > 1 else "before", int(sys.argv[2]) if len(sys.argv) > 2 else 8411)
    print(url, flush=True)
    threading.Event().wait()
