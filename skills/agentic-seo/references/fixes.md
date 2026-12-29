# The fix files

Every file is a draft for the owner to approve. Mark each gap `ASK THE OWNER: ...`. Don't fill a gap with a guess. If the site gives two prices or two return windows, write the one closest to the buy button (or on the policy page) in the drafts and ask about it once, in `facts`. A page with a gap in every line is no use to anyone: leave out what you don't know and it doesn't need.

## robots.txt
The script writes a group that lets the blocked search and user crawlers in and keeps the site's private paths private. Merge it into the live file and remove the older group for the same bots.

Training crawlers (GPTBot, ClaudeBot) are a separate choice. A site can refuse training and still appear in AI answers. Google-Extended is different: it also controls what Gemini may use to answer, so blocking it can keep a site out of Gemini. Tell the owner, and let them decide.

Does it open a page that was closed on purpose, like `/policies/` on an older Shopify theme? Tell the owner which line changes. If they want to keep it closed, put the same terms on the product page. The cart and the account pages stay closed.

If the firewall is the block, write the steps for their provider instead: allow the verified AI search and user bots, by the provider's verified-bot list and not by name alone, because names can be copied. Check the provider's current documentation first.

## structured-data.html
A helper for product feeds and Google results. Assistants often skip it, so it never replaces visible text. Fill the gaps it lists. It must match what visitors see: no rating, price or stock that is not on the page.

## product-facts.md
Text the owner can paste high on the product, pricing or service page:

- What it is, in one sentence with the category in it.
- Best for: one buyer and one job. Not for: one honest limit.
- Price, currency, what is included, extra costs such as shipping, setup or usage.
- Shop: stock, delivery time, return window, warranty.
- Software: plans, limits, integrations, API or MCP server, free trial.
- Service: area, turnaround, what happens after the first message.
- Small shop? Say it in the word buyers use: "an independent running shop in Austin". Only if it's true. In one large test, buyers who asked for an "independent" shop were shown small shops far more often. The word was tested in the question, not on the shop's page, so also teach it to your customers.

If two rivals are at the same price, better return terms are a strong reason for an agent to pick one. Suggest it as a business decision, not as text.

## product-page.html
For a price that's only in a script, missing stock or returns, a painted button, or checkout boxes with no label: the exact lines to paste, and where. You don't know the address the cart needs? Write `ASK THE DEVELOPER: the address that adds to the cart`. Only facts the site already states.

## proof.md
| Claim on the page | Where | What to ask the owner for | Rewritten once they answer |
|---|---|---|---|

Then list the trust facts that are missing (warranty, returns, who sells it, real reviews, certifications) and ask which of them are true today. Ask for something they can look up: "How many orders in 2026?", "Which customer can we name?", "What was the time before and after?"

## pages/
The content plan. One page for each buyer question that has none, ready to publish, 5 at most. Name them in the order to publish: `1-dark-on-video-calls.md`.

Order: questions where AI picks nobody yet, then questions where a rival wins with a page you can beat, then the rest. No answers saved yet? Start with the questions this product fits best. Leave out the plain "best [category]" question. A store that ranks itself first convinces nobody, so win that one with the lists.

Each page:

- Title = the buyer's question, word for word.
- First lines = the answer: one sentence, then 2 to 5 more on who it's for, what's included and the limit. 75 to 150 words, with the business's name, the price and one number. Read it alone. If it needs the text around it, rewrite it.
- The other headings are questions too.
- A table against the rivals the answers picked, or the ones the lists name most. Prices you read today, each with a link. From an older article? Say its date. Say what they do better.
- Who should skip it.
- The date it was updated.

Then add 1 to 3 next questions to the plan without a file. Take them from what the answers kept raising ("glasses came up in 6 of the 15 answers"), not from your own guess.

Already have a page on the topic? Improve that one. Don't publish a second page that competes with it.

## Pages about rivals
Up to 3, in this order. They go in `pages/` like the others. Take the same rival as in the report, or the one the person names. The one new customers name is best of all: ask. In the plan, `you-vs-rival.md` goes after the questions nobody answers yet, or first if they asked for it.

1. **`you-vs-rival.md`**, "[You] vs [Rival]".
   - First line: who should pick the rival. Second line: who should pick you. Third: what both of you include.
   - Then a table of 6 to 8 rows with numbers, not ticks: price, limits, what's included, setup, support, how to leave. Each number with the page it came from and the day you read it.
   - One thing the rival does better. A page with none reads like an ad.
2. **`alternatives.md`**, "[You] alternatives: who should leave us". Yes, about you. Someone will write it, so write the fair one. Three reasons to leave, and where to go for each. Then who should stay.
3. **`rival-a-vs-rival-b.md`**, "[Rival A] vs [Rival B]". You're not in the title.
   - Under the title: "We make [You], so check our numbers." Then one fair line on each, and the short answer.
   - The two rivals come first and the table is about them. Who should not buy A. Who should not buy B.
   - Only then "If neither fits": you, with one weakness of your own.
   - Five yes or no questions that lead to one of the three.

Rules for all three:
- Open the rival's page today for every number. A web tool can hand you an old stored copy: check its date. Can't find one? Write `UNKNOWN`, never a guess.
- Put the date at the top, and tell the owner to check it every 3 months. A rival's old price is a false claim.
- No review you didn't read, no "users say". Nothing about a rival you couldn't show them.
- Does the site already have one? Improve it. Put its missing half next to it: a page with the rival's price and not yours sells the rival.

## missing-answers.md
From the site-only test, see [site-only.md](site-only.md).

## headings.md
A table for the pages that sell: page, heading now, new heading, first sentence. The new heading is the question a buyer has at that point. The first sentence answers it on its own. `headings` in the audit lists what's there now. Keep the text under each one.

## pitches/
One short email for each list that names a rival and not this business, 3 to 5 at most. Best first: a page AI read often (or a search shows first), that names a rival for the same job. The owner sends them. You never do.

- Top of the file: the page, how to reach them, the date you checked, who is on it.
- The email, under 100 words: what is missing from their page, the product with its price and one or two facts, the offer to test it. No flattery and no payment for a good word.
- An entry they can paste.

Write a contact only if you saw it on their site. Don't guess an address. Skip a rival's own page, and say so when a list sells its places.

A business that sells to the same buyer and doesn't compete is a good target too.

Then `mentions.md`, only if needed: wrong facts to correct on outside pages, and a short review request for real customers. No reward, no script for what to say.

## Purchase blockers (step 6)
Put them in the report, in the order an agent meets them. Then the way to pay that fits the business:

- Shop: guest checkout first. Then a product feed, then Google's UCP where it is available.
- Software: public price and self-serve sign-up. Then an API, an MCP server or a command line tool.
- Data or API sold per call: x402 or machine payments from the payment provider.
- Local or service business: public price and online booking.

If they sell by invite or by sales call on purpose, say what an agent can't do and leave the choice to them. The step still scores as a fix, because it describes what an agent meets.
