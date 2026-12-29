# How to settle each check

The script reads up to 40 public addresses. Docs are bigger than that. For each `CHECK`, open the pages, then write the result and a quote in `findings.json`.

## 1. It hits a limit mid-job

Answer four questions from the docs:
1. How many calls, in how long, on each plan? A limit per user, per key and per workspace are different things. Write down which.
2. What does the API send at the limit? Look for 429 with `Retry-After`, or `RateLimit` headers.
3. Can a customer buy more alone, today, at a public price?
4. Is the limit next to the code example, or on another page? This one is advice, it doesn't fail anything. In one test agents missed a limit far more often when it sat only in the API reference.

Then do the maths on one real job. Example: "Export 200,000 contacts at 100 per call and 100 calls a minute: 20 minutes. At 1,000 calls a day: 2 days." Put the slowest job in the evidence. The docs don't say how many per call? Count one per call and say so.

**Pass:** 1, 2 and 3 are yes. **Fix:** any is no. Never send calls to find the limit.

## 2. You go down and say nothing

The script reads the public feed of the status page and works out how long each outage lasted and the longest gap between two updates.

- No feed? Open the history page and work it out for the last 3 major outages.
- The start is the time the company gave. If the outage began before that, the page can't show it. Ask the owner.
- An empty history isn't proof of no outages. Ask: "What was your last real outage, and is it on the page?"

**Pass:** a page an agent can read, and no gap over 60 minutes in a major outage. **Fix:** no page, no feed, or a longer gap.

## 3. Your error is a dead end

The script asks one address without a key, and one that doesn't exist right next to it. If that second one looks like a real record to the API (such as /contacts/some-name), judge it as a missing record. Read what came back, word for word. Then find the other common ones in the docs or the code: expired key, missing scope, 429, bad input, server down, plan too small.

For each one ask: with only this message, what does an agent do next?

| Message | Agent can act? |
|---|---|
| "Invalid credentials" | No. Is the key missing, wrong or expired? |
| "Please log in at our website" | No. Many agents have no browser |
| "Run `acme login`" | Only if it has a terminal |
| "Wait before retrying" | Hardly. How long, and which call? |
| "Limit reached. Call list_contacts again in 40 seconds." | Yes |

You can't see the others, in the docs or the code? Don't guess what they say. Ask the owner for them, and write in `now`: "Not in the docs". Dates and seconds in `better` are examples, so write them as `<date>` and `<seconds>`.

**Pass:** the common ones name the next step. **Fix:** any that doesn't. Put the worst 3 to 5 in `errors`, with the exact text you'd use.

## 4. It can't log in

Walk the docs as an agent whose owner said "connect us to this". Count the steps a person must do.

- **Good:** one yes from a person, then the agent has a key or OAuth login of its own.
- **Weak:** a person copies a key that can do everything and is shared with other tools.
- **Bad:** login only by browser, a code by text message each time, API access only after a sales call or on the top plan.

An MCP server with OAuth publishes `/.well-known/oauth-protected-resource`. The script looks for it on the website and on the API's own address. The MCP server may live somewhere else: open its page and look there.

**Pass:** the agent gets its own access, with scopes, after one yes. **Fix:** otherwise.

## 5. Your API does less than your app

List 8 to 12 jobs people do in the app every week. Take them from the product pages, the help center or the owner. For each, find the API call or MCP tool that does it. `audit.json` has the list of API actions if there's an OpenAPI file.

Mark each: yes, part, no. Put every "part" and "no" in `gaps`.

**Pass:** all yes. **Fix:** any part or no. With a usage file, `one_job` lists the accounts that use one feature only. They're the easiest to replace.

## 6. It can't see the price or the way out

- **Price:** what does the next step up cost? "Contact us" is a no.
- **Way out:** how does a customer get everything out, in what format, and how long does it take? Test the maths against the limit in reason 1.
- **Price rise:** how many days before does the customer hear about it? Look in the terms.

- **Leaving on time:** does it renew by itself, and how early must a customer say no? "In writing, 90 days before" is a trap an agent reads out loud to its owner. Quote it.

**Pass:** the first three are public text, and leaving takes 30 days' notice or less. **Fix:** otherwise. The 30 days are our line.

## 7. It left and you didn't notice

- Can the owner tell an agent's call from a person's? A log with only "API" doesn't count.
- Run the usage command on their export. Read `quiet` first: accounts whose agent called in the 46 days before, and not in the last 14.
- An agent that runs once a month will look quiet. Look at `last` and `before`, and say it's worth a message, not that they left.

**Pass:** calls are split and no agent has gone quiet. **Fix:** otherwise. **Check:** no data yet.
