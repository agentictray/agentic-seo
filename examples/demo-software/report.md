# pipewren.example: 0 of 7

Checked on 2026-12-28 with agentic-seo.

## Fix these first

1. **Write to Harbor Dental and Oakline Roofing today** Their agents stopped on 3 and 9 December. Each pays $400 a month. Harbor Dental hit your limit 212 times in its last week.
2. **Say when to call again, and sell more calls** Fernhill Legal pays $900 a month and hit your limit 640 times this week. Two of the three test agents named the limit as the reason to leave.
3. **Post every 30 minutes when you're down** On 9 November you said nothing for 5h 42m.

## The 7 steps

| | Step | Result | What we saw |
|---|---|---|---|
| 1 | Stop blocking them | FIX | /docs/rate-limits says "100 requests per minute and 5,000 requests per day" for each workspace. It doesn't say what the API sends at the limit. More means "contact your account manager". Editing 10,000 contacts takes 10,000 calls: the day is used up in 50 minutes and the job ends on day 2. **Send Retry-After and sell more calls on /pricing.** |
| 2 | Answer the exact question | FIX | On 9 Nov the API was down 6h 10m. You posted at 08:10 UTC and next at 13:52: 5h 42m with no word. The feed is there, but /status doesn't link to it. **Post every 30 minutes, even if nothing changed.** |
| 3 | Show you're safe to buy from | FIX | No key: "Invalid credentials". An address that doesn't exist: a web page that says "Page not found. Oops." The docs don't list any other error. **Say what to do next in every error, as JSON.** |
| 4 | Get on the "best X" lists | FIX | /docs/authentication says "Each workspace has one key. It has full access. Keys expire after 90 days. Enter the code we text you to renew it." Every agent shares it, and stops until a person types the code. **Give each agent its own key with scopes.** |
| 5 | Put returns next to the price | FIX | /features lists 10 jobs. 6 are in the API. 3 aren't: merge duplicates, reports and email sequences. Editing many contacts works only one by one. **Start with POST /contacts/bulk.** |
| 6 | Let agents check out as a guest | FIX | Team is public: "$400 a month, 10 people". The next step is "Enterprise: contact sales". No page I read says how to export. The terms say "We may change our fees at any time". **Publish the export and a 60-day price warning.** |
| 7 | Send an agent to buy from you | FIX | Your export splits agents from people. 2 paying accounts had an agent calling and it stopped: Harbor Dental on 3 Dec and Oakline Roofing on 9 Dec. Worth a message. It doesn't prove they left. **Write to both today.** |

## Your fixes, already written

- [agent-login.md](fixes/agent-login.md)
- [emails/1-harbor-dental.md](fixes/emails/1-harbor-dental.md)
- [emails/2-oakline-roofing.md](fixes/emails/2-oakline-roofing.md)
- [emails/3-tallow-studio.md](fixes/emails/3-tallow-studio.md)
- [emails/4-fernhill-legal.md](fixes/emails/4-fernhill-legal.md)
- [emails/5-marsh-and-vale.md](fixes/emails/5-marsh-and-vale.md)
- [errors.md](fixes/errors.md)
- [leaving.md](fixes/leaving.md)
- [limits.md](fixes/limits.md)
- [outage.md](fixes/outage.md)
- [price-change.md](fixes/price-change.md)
- [track-agents.sql](fixes/track-agents.sql)

## Free data only you can open

- **Your server log.** The pages ChatGPT, Claude and Perplexity open for a person who is asking right now. Run the script with: log access.log
- **Bing Webmaster Tools, AI Performance.** The searches Copilot ran before it used your pages. Free, and it can import your site from Google.
- **Google Search Console, Generative AI report.** Clicks and views from AI Overviews and AI Mode. Small sites may not see it yet.
- **Ask every new customer.** "How did you first hear about us?" Analytics can't see someone who asked an AI, then typed your address.

This shows what an agent can read and do on your site. Nobody can promise you a ranking or a sale.
