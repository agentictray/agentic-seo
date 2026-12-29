# When you're down

On 9 November you posted at 08:10 UTC, then at 13:52, then at 14:20. That is 5h 42m with no word in a 6h 10m outage.

## The error while you're down

```
HTTP/1.1 503 Service Unavailable
Retry-After: 900

{"error": "outage",
 "message": "The Pipewren API is down since 08:10 UTC. Call GET /contacts again in 15 minutes.",
 "next_update": "2026-11-09T08:40:00Z",
 "status": "https://pipewren.example/status"}
```

Times are from 9 November, as an example. Name the call that failed, and say what still works.

## The email, inside 30 minutes

```
The Pipewren API is down since 08:10 UTC. What still works: ASK THE OWNER.
Next update at 08:40, even if nothing changed.
https://pipewren.example/status
```

## The rule for the team

- Who posts: ASK THE OWNER: name, and who takes over at night.
- Every 30 minutes until it's fixed, even if nothing changed.
- The next day, one email: what broke, what changed.

## Tell agents where to look

Your feed works, but /status and /docs don't mention it. Add this line to both:

```
Status for agents: https://pipewren.example/api/v2/incidents.json
```
