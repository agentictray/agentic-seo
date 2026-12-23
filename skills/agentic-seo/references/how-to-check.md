# How to check points 2, 3, 4 and 7

## The 5 buyer questions (used by points 2, 4 and 7)

Write them the way a buyer talks to an assistant. No brand name in any of them.

1. The plain one: "best [category]"
2. A narrow job: "best [category] for [the exact buyer or use]"
3. A budget: "[category] under [amount]", or "cheapest [category] that does [job]"
4. A problem, with no category named: "how do I [job to be done]"
5. A decision: "[best-known rival] alternatives"

Show them to the person. They know which ones customers really ask.

## Point 2: answer the exact question

For each question, list 3 to 4 searches an assistant would run from it. They often add the year, "official", "price" or "reviews".

A question is answered when one page on the site:
- has a title or heading that matches it,
- gives the answer in its first lines,
- states the price as text where price matters.

A home page that mentions the topic in passing does not count. Record question, page found, verdict.

**Pass:** 4 of 5 answered. **Fix:** 3 or fewer. Draft the missing pages, 3 at most, most valuable first.

## Point 3: show you're safe to buy from

The question is whether an agent can see a reason to trust this seller over a cheaper one.

1. **Trust facts.** Look for the ones that fit the business. Shop: warranty, returns, who makes or sells it, real reviews. Software: named customers, security, terms, who is behind it. Service: license or insurance, named clients, years in business.
2. **Claims.** Take the 3 to 5 claims a buyer would base the choice on (usually the headline, the line under it, and the feature headings). Is there a real number, a named customer or a source next to each?

**Pass:** at least 2 trust facts that fit, and most main claims have proof. **Fix:** otherwise.

Don't tell the owner that adding quotes or statistics will get them cited. Newer tests don't show that. The point is trust.

Numbers inside screenshots, sample data and interface mock-ups are not proof.

## Point 4: get on the "best X" lists

Search the web for each question. From the first page of results, open the pages an assistant would lean on: lists, comparisons, reviews, videos, forum answers. Skip rivals' own product pages.

For each page note: address, who is on it, is this business on it, are its price and description right.

**Pass:** the business is on at least 2 of them and the facts are right. **Fix:** otherwise.

A web search is a stand-in for what assistants read. Say so. If the person has access to ChatGPT, Perplexity or Gemini, the pages those cite are better evidence.

## Point 7: send an agent to buy from you

**Ask.** Run each question 3 times, each time in a fresh context: a new subagent if you can start one, or a new chat that the person opens. Give it the question and nothing else. Do not mention the business, this audit or the website. A context that already knows the business is not a test.

Record each run in `fixes/buyer-test.csv`:

```
date,assistant,question,run,named,recommended,position,pages_cited,note
```

- `named`: the business appears in the answer.
- `recommended`: it is one of the picks. Being named and not picked is a separate result, so keep both.

Count how often the business appears. Don't read meaning into its position: assistants rarely give the same list twice. Three runs is a small sample, so ignore small changes from month to month.

Say which assistant you tested. A result from one says little about the others. Give the person the 5 questions to paste into the assistants you can't reach.

**Buy.** Walk the site as a customer: landing page, product or plan, cart or sign-up, up to the payment step. Use a browser tool if there is one. Stop before anything is submitted. Write down each place you got stuck, in order.

**Pass:** named in at least half of the runs, and the walk reached the payment step. **Fix:** otherwise. **Check:** you could not run both halves.
