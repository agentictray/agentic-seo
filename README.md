# agentic-seo

**Get AI agents to find you, pick you and buy from you.**

People now ask ChatGPT, Claude and shopping agents what to buy. This free skill shows you who they pick instead of you, and why. Then it writes the fixes, the pages and the emails you need to catch up.

![One run on a demo store: who AI picks, why it picks Lume Cube, the pages to publish, and a pitch to send](assets/one-run.png)

<sub>The store is made up. The run, the AI answers and the rivals are real (Claude with web search, 24 December 2026). [Open the whole run](examples/demo-store).</sub>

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

## What you get from one run

- **Your score out of 7**, and the 3 things to fix first.
- **Who AI picks instead of you.** 5 questions your buyers ask, 3 times each, every answer saved.
- **Why it picks them.** Their page next to yours: reviews, price, returns, who tested them. And the gap they left open for you.
- **The pages AI reads** before it answers, and who's on each one.
- **Pages ready to publish**, one for each buyer question you don't answer, in the order to post them.
- **Pitches ready to send** to the lists that name your rival and not you.
- **Your fixes as files:** robots.txt lines, your product as plain facts, claims that need proof.
- **A monthly tracker.** Run it again and see both months side by side, you against your rivals.

It all lands in one folder, with a report you can open in your browser.

## Use it

| What you want | What to say |
|---|---|
| Everything | `Run agentic-seo on mystore.com` |
| Beat one rival | `Why does ChatGPT pick acme.com and not me?` |
| Pages to post | `Write the pages my buyers are asking for` |
| Get on the lists | `Find the "best X" lists that skip me and write the pitches` |
| One quick answer | `Is my site blocking ChatGPT?` |
| The fixes in your code | `Run agentic-seo on this project and fix what you can` |
| What changed this month | `Run agentic-seo again and compare` |

## The 7 steps

![The same demo store before and after the fixes: 0 of 7, then 5 of 7](assets/before-after.png)

1. **Stop blocking them.** Your robots.txt can say yes while your firewall says no.
2. **Answer the exact question.** The price, who it's for, what's included.
3. **Show you're safe to buy from.** In tests, agents picked the store they trusted over the cheaper one 72% of the time.
4. **Get on the "best X" lists.** Find the ones naming your rivals. The pitches are already written.
5. **Put returns next to the price.** Same price, two stores? In tests, the better return policy got picked 86% of the time.
6. **Let agents check out as a guest.** In tests, not one agent got past a forced login.
7. **Send an agent to buy from you.** Write down where it gets stuck. Fix the top 3. Repeat next month.

The demo store stops at 5. The last 2 need real reviews and time, and we don't fake those.

[Where the numbers come from](skills/agentic-seo/references/evidence.md)

## Before you run it

- It only reads public pages. It never logs in, sends a form or pays.
- It never sends an email. The pitches are drafts, you press send.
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
