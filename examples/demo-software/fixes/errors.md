# Errors, rewritten

I saw the first two myself. For the others the docs give no text, so copy the current one in before you change it.

| When | Now | Say this |
|---|---|---|
| No key | `Invalid credentials` | `No key in this request. Send your Pipewren API key. No key yet? Ask your user to create one in Settings.` ASK THE OWNER: the exact header, the docs don't name it |
| Wrong address | A web page: "Page not found. Oops." | `{"error": "not_found", "message": "No such address. All of them: https://pipewren.example/openapi.json"}` |
| Expired key | ASK THE OWNER | `This key expired on <date>. Ask your user to renew it in Settings, then call GET /contacts again.` |
| At the limit | ASK THE OWNER (docs: "requests fail until the window resets") | `Limit of 100 requests a minute reached. Call GET /contacts again in 40 seconds.` |
| Bad input | ASK THE OWNER | `"email" is missing. Example: {"email": "ana@example.com"}` Use your real field names |
| Down | ASK THE OWNER | See outage.md |

Every API error should be JSON, never a web page. Name the call that failed. Never put a full key in an error.
