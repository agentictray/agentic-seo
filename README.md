# agentic-seo

**Get AI agents to find you, pick you and buy from you.**

People now ask ChatGPT, Claude and shopping agents what to buy. This free skill checks if they can find your site, trust it and pay. Then it writes the fixes.

![The same demo store before and after the fixes: 0 of 7, then 4 of 7](assets/before-after.png)

<sub>The store is made up, the runs are real. "Check" means it needs real buyers and reviews. [See both reports and the fixes](examples/demo-store).</sub>

## Install

Paste this to your agent:

```
Install the skill from https://github.com/agentictray/agentic-seo and run it on mystore.com
```

Or in your terminal:

```bash
npx skills add agentictray/agentic-seo
```

For Claude Code, Codex, Cursor and any agent that reads `SKILL.md` files. No API keys.

## Use it

| What you want | What to say |
|---|---|
| The full check | `Run agentic-seo on mystore.com` |
| One quick answer | `Is my site blocking ChatGPT?` |
| The fixes in your code | `Run agentic-seo on this project and fix what you can` |
| What changed since last month | `Run agentic-seo again and compare` |

You get a score out of 7, the 3 things to fix first, and the fixes as files: robots.txt lines, your product as plain facts, drafts of missing pages, and the lists to get on.

## The 7 steps

1. **Stop blocking them.** Your robots.txt can say yes while your firewall says no.
2. **Answer the exact question.** The price, who it's for, what's included.
3. **Show you're safe to buy from.** In tests, agents picked the store they trusted over the cheaper one 72% of the time.
4. **Get on the "best X" lists.** Find the ones naming your competitors and email the author.
5. **Put returns next to the price.** Same price, two stores? In tests, the better return policy got picked 86% of the time.
6. **Let agents check out as a guest.** In tests, not one agent got past a forced login.
7. **Send an agent to buy from you.** Write down where it gets stuck. Fix the top 3. Repeat next month.

[Where the numbers come from](skills/agentic-seo/references/evidence.md)

## Before you run it

- It only reads public pages, about a dozen. It never logs in, sends a form or pays.
- It changes nothing on your live site. You approve every fix.
- It never makes up reviews or numbers. If a fact is missing, it asks you.
- Nobody can promise you a spot in an AI answer. This doesn't either.
- Codex blocks network access by default. Say yes when it asks, or it can't read your site.

<details>
<summary>Other ways to install</summary>

**Claude Code plugin**

```
/plugin marketplace add agentictray/agentic-seo
/plugin install agentic-seo@agentic-seo
```

**By hand**

```bash
git clone https://github.com/agentictray/agentic-seo
mkdir -p ~/.claude/skills && cp -r agentic-seo/skills/agentic-seo ~/.claude/skills/
```

For Codex and Cursor, copy it to `~/.agents/skills/`.

**Just the script.** It checks most of steps 1, 5 and 6. Needs Python 3.9 or newer.

```bash
python3 skills/agentic-seo/scripts/agentic_seo.py audit mystore.com
python3 skills/agentic-seo/scripts/agentic_seo.py report
```

</details>

## License

MIT. Made by Traiano at [Forward](https://tryforward.ai), AI agents that find companies ready to buy what you sell. Ideas borrowed from [OpenAEO](https://github.com/wespreadjam/openaeo), [marketingskills](https://github.com/coreyhaines31/marketingskills) and the [agentic readiness guide](https://github.com/forter/agentic-readiness-guide). No code from them.

Got a wrong result? [Open an issue](https://github.com/agentictray/agentic-seo/issues).
