# What to write for each reason

Write each file so the owner can paste it today. Fill in the real product, addresses and numbers. A number you don't know is `ASK THE OWNER: ...`.

## 1. `limits.md`

For the pricing page and next to the first code example:

```
API limit: 600 calls a minute, 200,000 a day.
Over it: we slow you down, we don't stop you.
More: $20 for each extra 100,000 calls. Turn it on at acme.com/settings/usage. No call needed.
```

For the API, on every answer and at the limit. `Retry-After` is the standard one and every client knows it. `RateLimit` is still a draft at the IETF, so send both.

```
HTTP/1.1 429 Too Many Requests
Retry-After: 40
RateLimit-Policy: "minute";q=600;w=60
RateLimit: "minute";a=0;w=40

{"error": "rate_limited",
 "message": "Limit of 600 calls a minute reached. Call GET /contacts again in 40 seconds.",
 "retry_after_seconds": 40,
 "need_more": "https://acme.com/settings/usage"}
```

Best of all: one call that does the big job, so nobody has to loop. Name the job that hurts most.

## 2. `outage.md`

Three pieces.

The error while you're down:

```
HTTP/1.1 503 Service Unavailable
Retry-After: 900

{"error": "outage", "message": "Sending is down since 14:05 UTC. Reading and export work.",
 "next_update": "2026-12-28T14:35:00Z", "status": "https://status.acme.com"}
```

The email, inside 30 minutes:

```
We're down since 14:05 UTC. Reading and export still work, sending doesn't.
Next update at 14:35, even if nothing changed.
```

The rule for the team: who posts, every 30 minutes, until it's fixed. Then one email the next day: what broke, what changed.

## 3. `errors.md`

A table: when, what it says now, what to say instead. Copy "now" word for word.

A good error names four things: what went wrong, what to do next, which call to make again, and when. Write for an agent that has only your tools. No browser, no terminal.

| When | Say |
|---|---|
| No key | `No key in this request. Send it as Authorization: Bearer <key>. No key yet? Ask your user to create one at acme.com/settings/keys.` |
| Expired key | `This key expired on 12 Dec. Ask your user to renew it at acme.com/settings/keys, then call GET /contacts again.` |
| Missing scope | `This key can read contacts, not edit them. It needs contacts:write. Ask your user to add it at acme.com/settings/keys.` |
| Wrong address | `No such address. Closest: GET /contacts, GET /contacts/{id}. All of them: acme.com/openapi.json` |
| Bad input | `"email" is missing. Example: {"email": "ana@example.com"}` |

Never put a full key, a stack trace or another customer's data in an error. For MCP tools, name the tool to call: `Your login expired. Call the login tool, then call list_contacts again.` Only name a tool that exists.

## 4. `agent-login.md`

Pick the smallest step they don't have yet:
1. A key for each agent, with a name, scopes, its own limit and an off switch.
2. An MCP server with OAuth, so a person clicks yes once. It needs `/.well-known/oauth-protected-resource`, and a 401 that points to it: `WWW-Authenticate: Bearer resource_metadata="https://api.acme.com/.well-known/oauth-protected-resource"`
3. Let the agent start alone and let a person claim the account later. An `auth.md` file on your site is one way to explain it to them.

## 5. `gaps` in the report

One row for each job the app does and the API doesn't. Order by how many people do it each week. `fix` is the call to build, with its address.

## 6. `leaving.md` and `price-change.md`

For the docs:

```
## Leaving
Export everything: GET /export, or acme.com/settings/export.
You get CSV and JSON. 100,000 contacts take about 5 minutes.
We keep your data for 30 days, then delete it.
```

Does the contract renew by itself, or ask for notice in writing? Write the date and the way to say no in the same place, and tell the owner that 30 days and one click is the easy fix. That's their decision.

It feels wrong to publish this. An agent that compares two tools reads it as low risk.

The price rise, 60 days before, by email and in the API changelog:

```
On 1 March your plan goes from $400 to $450 a month.
What you get for it: 2x the API limit from today.
You used 81% of your limit last month. Don't want it? Export is at acme.com/settings/export.
```

Every number in it has to be true for that account.

## 7. `track-agents.sql` and `emails/`

First save who called. On every request store `via`: `agent` when the key belongs to an agent, the login came through MCP, or the user agent names one. `person` for the app. Then, in Postgres:

```sql
-- the file for: software.py usage events.csv
select account_id as account, at::date as date, via, action as feature, status_code as status, count(*) as calls
from api_events
where at > now() - interval '120 days'
group by 1, 2, 3, 4, 5;

-- every Monday: agents that called before and not in the last 14 days
select account_id, max(at)::date as last_call, count(*) as calls_before
from api_events
where via = 'agent' and at > now() - interval '60 days'
group by 1
having max(at) < now() - interval '14 days'
order by calls_before desc;
```

Table and column names are examples. Use theirs.

One email for each paying account at risk, 4 lines at most. Say what you saw, offer one thing, ask one question.

| What happened | The offer |
|---|---|
| Agent stopped | "Your agent's last call was on 3 Dec. It hit our limit 212 times between 27 Nov and 3 Dec. Want a higher limit so it can finish? [ASK THE OWNER: what we can offer]" |
| Pays, doesn't use it | "You've paid $900 since September and haven't used it. Want 20 minutes to set it up, or should we stop charging you? [ASK THE OWNER: refund?]" |
| Hits the limit, still active | "Your agent hit our limit 640 times this week. Which job is it running? There may be one call that does it all." |
| Calls dropped by half | "Your agent went from 518 calls a week to 168. Did a job stop working, or did you not need it?" |
| Uses it for one job | "You only use us for X. Your data can already do Y. Here's the call." |

Never offer money, a limit or a discount the owner hasn't agreed to: write `ASK THE OWNER`. Don't write "we noticed your AI agent" in a way that sounds like spying. Say which usage log it came from if they ask.
