# Free data only the owner can open

Offer these at the end, one line each. If the person gives you a file or a screenshot, use it and update the plan.

## Server log: the pages AI opens for a person right now
`ChatGPT-User`, `Claude-User` and `Perplexity-User` show up when someone's chat opens a page to answer them. `GPTBot` is training, so it doesn't count here.

```
python3 SKILL_DIR/scripts/agentic_seo.py log access.log
```

It reads the file on this computer and sends nothing. It starts with who got turned away: 403 is refused, 429 is "slow down". Put those pages first, a product page before the rest. Then find the rule in the firewall. A visit that Cloudflare stops never reaches this file: there, open Security, Events, and filter by the same names.

The top pages are the real sales pages: put the name, the price and who it's for in their first lines. Redirect the dead ones. On Cloudflare, the person can filter by the same names and export.

## Bing Webmaster Tools, AI Performance
It shows the searches Copilot ran ("grounding queries") and the page it used. Look for a buying question answered with an old blog post, then put the price and a link to the right page at the top of that post. It covers Copilot and Bing, not ChatGPT, Claude or Gemini.

## Google Search Console, Generative AI report
Views and clicks from AI Overviews and AI Mode, not the Gemini app. Small sites may not see it. Many views and almost no clicks? Give people a reason to visit: a price, a calculator, a comparison.

To find buyers in the normal report, filter queries with this regex and sort by impressions:

```
\b(vs|versus|alternatives?|competitors?|compare|comparison|pricing|price|cost|reviews?|best)\b
```

## Gemini links
Some links in a Gemini answer contain `#:~:text=`. Open one in Chrome and it highlights the passage on the rival's page that it points to. Write down what comes back again and again (a price, a limit, a feature), then put your own version on your page in one plain sentence.

## Ask new customers
"How did you first hear about us?", as an open question at checkout or on the first call. Someone who asked an AI and then typed your address looks like direct traffic.
