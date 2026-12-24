# How to check steps 2, 3, 4 and 7

## The 5 buyer questions

Write them the way a buyer talks to an assistant. No brand name in any of them.

1. The plain one: "best [category]"
2. A narrow job: "best [category] for [the exact buyer or use]"
3. A budget: "[category] under [amount]", or "cheapest [category] that does [job]"
4. A problem, with no category named: "how do I [job to be done]"
5. A decision: "[best-known rival] alternatives"

Show them to the person. They know which ones customers really ask. Save them in `agentic-seo/questions.json`:

```json
{
  "brand": "Northbeam",
  "also_called": ["Northbeam Lamps", "Arc Lamp"],
  "questions": ["What's the best desk lamp for a home office?", "Which desk lamp makes me look good on video calls?"]
}
```

Next month, ask the same questions with the same assistant. Add new ones at the end and never reword an old one, or the months can't be compared.

## Ask AI (used by steps 4 and 7)

Ask each question 3 times, each time in a fresh context with web search: a new subagent if you can start one, or a new chat the person opens. Give it the question, and ask it to search the web and list the pages it used. Don't mention the business, this check or the website. A context that already knows the business is not a test.

Save each answer word for word as `agentic-seo/answers/<date>/<assistant>/q<question>-<run>.md`, for example `answers/2026-01-31/chatgpt/q2-1.md`. Line 1 lists who it tells the reader to buy, first pick first:

```
picks: Lume Cube; Logitech

Get the Lume Cube Edge Light 2.0 if you want one lamp that...
```

- Use brand names, spelled the same way in every file. Write `picks: none` when it picks nobody.
- Leave out a brand it warns against, and the brand the question itself names.
- Keep the links in the answer. The script counts them.

Then count:

```
python3 SKILL_DIR/scripts/agentic_seo.py answers
```

It prints who gets picked, who wins each question, and the pages to open. Don't count by hand.

Say which assistant you asked. One assistant says little about the others, so give the person the 5 questions to paste into the ones you can't reach, and save those answers the same way. Three runs is a small sample: ignore small changes from month to month.

## Step 2: answer the exact question

For each question, list 3 to 4 searches an assistant would run from it. They often add the year, "official", "price" or "reviews".

A question is answered when one page on the site:
- has a title or heading that matches it,
- gives the answer in its first lines,
- states the price as text where price matters.

A home page that mentions the topic in passing does not count. Record question, page found, verdict.

**Pass:** 4 of 5 answered. **Fix:** 3 or fewer. Draft the missing pages, see fixes.md.

## Step 3: show you're safe to buy from

The question is whether an agent can see a reason to trust this seller over a cheaper one.

1. **Trust facts.** Look for the ones that fit the business. Shop: warranty, returns, who makes or sells it, real reviews. Software: named customers, security, terms, who is behind it. Service: license or insurance, named clients, years in business.
2. **Claims.** Take the 3 to 5 claims a buyer would base the choice on (usually the headline, the line under it, and the feature headings). Is there a real number, a named customer or a source next to each?

**Pass:** at least 2 trust facts that fit, and most main claims have proof. **Fix:** otherwise.

Don't tell the owner that adding quotes or statistics will get them cited. Newer tests don't show that. The point is trust.

Numbers inside screenshots, sample data and interface mock-ups are not proof.

## Step 4: get on the "best X" lists

Open the pages the answers cited, most cited first, until you have read 5 to 10. No answers yet? Search the web for each question and open the lists, reviews, videos and forum answers on the first page of results. That is a stand-in for what assistants read, so say so.

For each page note: address, which brands it names, is this business on it, are its price and description right. Put it in `pages`. Only list a page you opened. If a page won't open, leave it out and say so.

**Pass:** the business is on at least 2 of them and the facts are right. **Fix:** otherwise.

## Why AI picks your rival

Take the rival that wins the question worth most to this business. Compare what an agent can see, row by row:

| Row | Where to look |
|---|---|
| Tested by, on a list | The pages the answers cited |
| Reviews | Their product page: how many, what score |
| Price, stock, returns, warranty | In the text of the page, or hidden in a script or one click away |
| The buyer's exact job | Do they have a page or a section for it? |
| Specs the answers repeat | Look at what the answers praise. Is yours on the page? |

Open their page today. Keep the 4 to 6 rows where you differ, and link the source. Then write the `opening`: something true about this business that the rival leaves out. Say "likely reason", never "the reason". Nobody outside the AI company can see why it picked.

## Step 7: send an agent to buy from you

**Ask.** Use the saved answers. Being named and not picked is a separate result, so say both. Don't read meaning into the position: assistants rarely give the same list twice.

**Buy.** Walk the site as a customer: landing page, product or plan, cart or sign-up, up to the payment step. Use a browser tool if there is one. Stop before anything is submitted. Write down each place you got stuck, in order.

**Pass:** named in at least half of the answers, and the walk reached the payment step. **Fix:** otherwise. **Check:** you could not run both halves.
