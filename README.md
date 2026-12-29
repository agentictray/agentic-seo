# agentic-seo

**Shows you who ChatGPT and other AI pick instead of you, and writes what you need to change that.**

![Who AI picks for a desk lamp: BenQ in 40% of answers, Lume Cube 33%, Xiaomi 33%, Quntis 27%, IKEA 20%, you 0%](assets/agentic-seo.jpg)

## Install

Paste this to your AI agent:

```
Install the skill from https://github.com/agentictray/agentic-seo and run it on my site
```

Or in your terminal:

```bash
npx skills add agentictray/agentic-seo
```

Free. Works in Claude Code, Codex and Cursor.

## What you get

- Who AI picks when your buyers ask, and why. 10 questions, 3 times each.
- Your page next to your competitor's: price, reviews, returns, who tested it.
- The 3 things to fix first on your site, with the files to paste.
- Pages to publish, one for each question you don't answer.
- An email for each "best of" list that skips you.
- Next month, the same questions again, so you see what moved.

## Ask it

- `Run agentic-seo on mystore.com`
- `Why does ChatGPT pick acme.com and not me?`
- `Find every price and policy on my site that disagrees`
- `Press Add to cart on mystore.com and tell me what's in the cart`
- `Would my customers' AI agents drop myproduct.com?`
- `Run agentic-seo again and compare`

## Good to know

- It only reads public pages. It never logs in, pays, sends an email or changes your live site.
- A full run asks your AI about 30 short questions, on your own plan. Say "quick run" for 6.
- In Codex, say yes when it asks for network access, or it can't read your site.
- Nobody can promise you a place in an AI answer.

See a full run: [a lamp store](examples/demo-store), [a shoe shop](examples/demo-shop), [a software company](examples/demo-software). [Where the numbers come from](skills/agentic-seo/references/evidence.md).

MIT license. Made by [Traiano](https://github.com/agentictray).
