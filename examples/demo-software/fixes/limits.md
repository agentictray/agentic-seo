# Limits

## Put this on /pricing and at the top of /docs, next to the first code example

```
API limit: 100 requests a minute and 5,000 a day, per workspace.
All your agents and people using the API share it.
Over it: requests fail with a 429 that says when to call again.
More: ASK THE OWNER: price for each extra block of requests. Turn it on at ASK THE OWNER: address of the settings page. No call needed.
```

Today /docs/rate-limits says "To raise your limit, contact your account manager." Replace that line with the last one above.

## Send this at the limit

Minute limit, on a contacts call:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 40
RateLimit-Policy: "minute";q=100;w=60, "day";q=5000;w=86400
RateLimit: "minute";a=0;w=40

{"error": "rate_limited",
 "message": "Limit of 100 requests a minute reached. Call GET /contacts again in 40 seconds.",
 "retry_after_seconds": 40,
 "need_more": "ASK THE OWNER: address of the settings page"}
```

Day limit: same shape. `Retry-After` is the seconds until the day resets, and the message says "Limit of 5,000 requests a day reached."
The 40 seconds is an example. Fill in the real wait, and name the call that failed.
Send the two `RateLimit` headers on normal answers too. They are still an IETF draft, so keep `Retry-After`: it is the standard one.

## Build this first

`POST /contacts/bulk`: edit many contacts in one call.
Today 10,000 contacts take 10,000 calls. At 100 a minute the agent uses up the day in 50 minutes, then waits. The job finishes on day 2.
