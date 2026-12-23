# What we know, and how sure we are

Checked on 23 December 2026. Agents change monthly, so date every number you repeat. Quote the limit together with the number.

## 1. Stop blocking them: strong
- [OpenAI](https://developers.openai.com/api/docs/bots.md): sites that opt out of OAI-SearchBot are not shown in ChatGPT search answers. [Anthropic](https://support.claude.com/en/articles/8896518) and [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers.md) document separate search, user and training crawlers.
- The firewall blocks more often than robots.txt. In [one scan of 1,000 sites](https://vitalhound.com/research/ai-shopping-readiness), 81 of the 83 that turned an AI agent away allowed it in robots.txt. Limit: the author sells scans, and the sites were not random.
- In [a decoy test](https://www.advancedwebranking.com/blog/what-ai-search-crawlers-read), ChatGPT, Claude, Gemini, Perplexity and Meta AI reported the number in the raw HTML, not the one loaded by JavaScript. Limit: a summary of someone else's test, and some other assistants read the JavaScript.

## 2. Answer the exact question: medium
- In [15 million ChatGPT searches](https://ahrefs.com/blog/query-fan-out-chatgpt/) (August to September 2026), "2026" was in 22.9%, "official" in 13.1%, "price" in 8.9% and "reviews" in 3.6%. Limit: free, logged-out use of one model.
- Of 949 pages an AI did not cite [in one study](https://arxiv.org/abs/2603.09296), 65.5% did not address the question and 23.6% could not be loaded or read properly.

## 3. Show you're safe to buy from: strong in tests, for trust
- In 275 comparisons on real stores, agents picked the more trusted seller over the cheaper one 72% of the time ([a16z](https://a16z.com/welcome-to-the-b2a-economy-how-agents-buy/), November 2026).
- Adding statistics or quotes to get cited is not a reliable trick. The [2024 paper](https://arxiv.org/html/2311.09735v3) behind that advice used a much older model. A [newer one](https://arxiv.org/abs/2603.09296) (revised November 2026) reports little change on a later model. Limit: we read summaries of the newer paper, not its full text.

## 4. Get on the "best X" lists: medium, correlations only
- Lists were 40.9% of the pages cited on buying questions in [1.06 million AI citations](https://wix.com/studio/ai-search-lab/research/content-types-most-cited-by-llms) (March 2026). In professional services, 80.9% of the cited lists were written by someone else. Limit: both authors sell AI visibility tools.
- Which sites count changes fast. [ChatGPT cut its Reddit citations by 81%](https://www.inc.com/victoria-salves/chatgpt-suddenly-cut-reddit-citations-by-81-percent-new-report-found/91394126) in August 2026 by one measure.

## 5. Put returns next to the price: strong in tests
From [a16z and The Prompting Company](https://a16z.com/welcome-to-the-b2a-economy-how-agents-buy/) (23 November 2026), 11,307 runs of four shopping agents:
- At the same price, the store with the better return policy was picked 86% of the time.
- A product picked by one agent had a 73% chance of being picked by at least one other.

## 6. Let agents check out as a guest: strong in tests
- In the same study, agents reached the end of checkout in 81% of runs on stores with guest checkout. On stores that need an account, every run stopped early.

## 7. Send an agent to buy from you: strong that one check is not enough
- In [almost 3,000 runs of 12 prompts](https://searchengineland.com/ai-recommendation-lists-rarely-repeat-study-468076) (January 2026), the chance of getting the same list twice was under 1 in 100. So count how often you appear, not your position.

## What does not work, or is not proven
- **llms.txt as a way to rank.** [Of 137,210 domains](https://ahrefs.com/blog/llmstxt-study/), 97% of llms.txt files got no requests in May 2026. Useful for developer docs read by coding agents.
- **Structured data as a way to get cited.** [1,885 pages that added it](https://ahrefs.com/blog/schema-ai-citations/) saw no real change. Keep it for product feeds and Google results.
- **Any promise of a rank in an AI answer.** We found no evidence for one.
