# What we know, and how sure we are

Checked on 28 December 2026. Agents change monthly, so date every number you repeat. Quote the limit together with the number.

Nobody has published a study of how often agents make companies cancel software. What exists is one company's detailed story, plus good tests on parts of it. Say that if someone asks.

## The story: one company
SaaStr, 3 people and 20+ agents, writes about its own vendors. In each case the agent advised and people decided.
- It [left Marketo](https://www.saastr.com/your-agents-are-about-to-start-firing-your-vendors-ours-fired-marketo/) after ten years. The agent got "roughly an hour a day of usable API, then it stalls". The company also names a price rise and weak support, and says it would have stayed at $20,000 with a higher limit.
- A vendor it doesn't name [was down for a day](https://saastr.com/our-core-vendor-was-down-for-24-hours-our-ai-agent-replaced-them-before-they-came-back-up) in October 2026. No status update, no email. The agent set up a replacement the same day. "Silence is the worst possible response."
- It [cancelled Notion](https://saastr.com/we-churned-notion-after-7-years-our-ai-agent-took-its-last-job) after 7 years. No outage and no complaint. One job was left, and the agent took it.
- It [stayed with Brex](https://saastr.com/how-agents-churn-differently-than-humans-they-pick-before-anyone-shops-leave-without-telling-you-and-rarely-come-back). The agent found the other option about the same and advised staying. The same page lists what sends an agent looking: the product breaks, the price jumps, a limit blocks real work, a weak API or MCP server, a security problem.

None of these companies has anything to do with this skill.

## 1. Limits: medium
- When a limit was only in the API reference, agents missed it in 15.9% of runs, against 2.3% when it was stated clearly ([Mintlify and Ora](https://www.mintlify.com/blog/how-agents-use-documentation), December 2026, 11,000+ runs). Limit: Mintlify sells docs hosting.
- `RateLimit` headers are [an IETF draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/), not a standard yet. `Retry-After` is standard and wins when both are sent.

## 2. Outages: one story
- Only the SaaStr case above. The 60-minute line is ours.

## 3. Errors: strong in tests
From [a study of 150 popular MCP servers](https://arxiv.org/abs/2609.35381) (September 2026, 3,001 error messages, 5 OpenAI models that had only tools):
- At a rate limit, "Wait before retrying." got 6% of tasks back on track. Naming the call to repeat got 88%.
- With an expired login, telling the agent to run a terminal command got 45%. Naming the login tool got 84%.
- 62 of 67 login errors sent the agent to a terminal, a settings file or a web page.
- Limit: a preprint, OpenAI models only, no terminal and no browser.

## 4. Login: direction, no numbers on churn
- Companies are building it: [Cloudflare](https://blog.cloudflare.com/temporary-accounts) gives an agent a temporary account for 60 minutes, and a person can claim it.
- We found no test that measures how many customers a missing agent login costs.

## 5. API against app: one story
- "Missing endpoints, poor docs, or tools an agent can't use reliably" is on SaaStr's list. No study found.

## 6. Price and way out: weak to medium
- Asked why it picked one logging tool, Claude Code answered "You can switch vendors later by changing config, not code" ([Amplifying](https://amplifying.ai/research/codex-vs-claude-code-december-2026), December 2026). That's the reason it gave in one answer. It doesn't prove what drives the choice.

## 7. Agents that go quiet: one story, plus the trend
- At Linear, agents made 2.44 million issues in the week of 3 August 2026, against 2.48 million by people and other integrations ([Amplifying](https://amplifying.ai/research/coding-agents-2026)). So a login count can miss half the use. Limit: one product, for software teams.
- The 14 and 60 days are ours. Change them if the product is used monthly.

## Not proven
- Any forecast of how many customers will leave because of agents.
- That closing these reasons lowers churn. We haven't measured it.
