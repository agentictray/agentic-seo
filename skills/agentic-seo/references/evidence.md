# What we know, and how sure we are

Checked on 24 December 2026, and the last section on 28 December. Agents change monthly, so date every number you repeat. Quote the limit together with the number.

## 1. Stop blocking them: strong
- [OpenAI](https://developers.openai.com/api/docs/bots.md): sites that opt out of OAI-SearchBot are not shown in ChatGPT search answers. [Anthropic](https://support.claude.com/en/articles/8896518) and [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers.md) document separate search, user and training crawlers.
- The firewall blocks more often than robots.txt. In [one scan of 1,000 sites](https://vitalhound.com/research/ai-shopping-readiness), 81 of the 83 that turned an AI agent away allowed it in robots.txt. Limit: the author sells scans, and the sites were not random.
- Google-Extended is not only about training. [Google](https://developers.google.com/crawling/docs/google-extended) says it also controls grounding in Gemini and its other AI products outside Search. It does not change Google Search. So a site that blocks it may be missing from Gemini. Tell the owner, and let them choose.
- In [a decoy test](https://www.advancedwebranking.com/blog/what-ai-search-crawlers-read), ChatGPT, Claude, Gemini, Perplexity and Meta AI reported the number in the raw HTML, not the one loaded by JavaScript. Limit: a summary of someone else's test, and some other assistants read the JavaScript.

## 2. Answer the exact question: medium
- In [15 million ChatGPT searches](https://ahrefs.com/blog/query-fan-out-chatgpt/) (August to September 2026), "2026" was in 22.9%, "official" in 13.1%, "price" in 8.9% and "reviews" in 3.6%. Limit: free, logged-out use of one model.
- Of 949 pages an AI did not cite [in one study](https://arxiv.org/abs/2603.09296), 65.5% did not address the question and 23.6% could not be loaded or read properly.

- Headings as questions: Webflow rewrote the headings on 10 pages and left 10 similar pages alone. After four weeks, visits from AI were up 58% against the control group, [reported by Graphite](https://graphite.io/five-percent/how-webflow-turned-ai-chats-into-a-growth-channel), the agency that ran it with them. Limit: 20 pages, one company, visits and not sales.
- Passages Google's AI Mode quotes had a middle length of 117 words, and about 80% gave the answer in the first sentence in [15.7 million citations](https://searchengineland.com/what-15-7-million-ai-mode-citations-reveal-about-getting-quoted-by-google-483393). Limit: a sponsored article by a vendor. It shows what gets quoted, not why.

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

## Added in version 1.3
- **Pages that say "added" to an empty cart.** In [Merkle's Black Friday test](https://www.merkle.com/en/merkle-now/articles-blogs/2026/merkle-experiment-shows-why-getting-recommended-ai-isnt-enough.html) (23 November to 1 December 2026), 18 of one agent's 33 tries to fill a cart failed. Some pages had said "added". Limit: one person, two agents, and Merkle calls it direction, not market share.
- **Questions about after the sale.** Of 88 Shopify stores asked through Shopify's own agent tool, 70 gave a usable return window, 5 said what happens with opened items, 2 how to cancel, and none the shipping cost to Boston with a date ([Search Engine Journal](https://www.searchenginejournal.com/your-store-is-agent-ready-by-default-we-tested-122-shopify-stores/591767/), October 2026). Limit: one auditor, and some of these stores do show shipping in a live checkout.
- **One number changed.** Asked for an email service, coding agents picked Resend first 63.9% of the time for 500 emails a month and 0% for 500,000 ([Amplifying](https://amplifying.ai/research/email-provider-choice), 7 December 2026). Limit: developer tools, a few agents.
- **One word changed.** With "independent" in the question, small and local shops went from about a third of the shops named to almost four in five. "Local" and "near me" did much less ([Search Engine Land](https://searchengineland.com/chatgpt-google-ai-favor-large-retailers-shopping-answers-492590), on a Lightspeed and Vaer study of 20,000 prompts). Limit: Lightspeed sells to small shops. Nobody tested the word on the shop's own page.
- **"A vs B" with a third company.** Lever's page about Greenhouse and Ashby was in 27 of 240 AI answers about hiring software, Ashby's own page in 18 ([Foundation](https://foundationinc.co/lab/versus-layer-ai-comparison-pages/), September 2026). Limit: one page, an agency's test, and nobody knows why it won.
- **"You vs rival" pages.** At PostHog about 10% of their readers later signed up, against about 2.5% for its other posts ([PostHog](https://posthog.com/blog/comparison-content-guide), 2025 numbers). Limit: people who compare are close to buying anyway, and most didn't come from AI.
- **The headline test** is ours. No study shows that a clearer headline gets you picked more.

## What does not work, or is not proven
- **llms.txt as a way to rank.** [Of 137,210 domains](https://ahrefs.com/blog/llmstxt-study/), 97% of llms.txt files got no requests in May 2026. Useful for developer docs read by coding agents.
- **Structured data as a way to get cited.** [1,885 pages that added it](https://ahrefs.com/blog/schema-ai-citations/) saw no real change. Keep it for product feeds and Google results.
- **Any promise of a rank in an AI answer.** We found no evidence for one.
