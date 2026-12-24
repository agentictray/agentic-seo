# How to check steps 2, 3, 4 and 7

Ask AI first: [ask-ai.md](ask-ai.md). Its answers feed steps 4 and 7 and everything after.

## Step 2: answer the exact question

The first 5 questions count for the score.

A question is answered when one page on the site:
- has a title or heading that matches it,
- gives the answer in its first lines,
- states the price as text where price matters.

A home page that mentions the topic in passing does not count. Record question, page found, verdict.

**Pass:** 4 of 5 answered. **Fix:** 3 or fewer. Draft the missing pages, see [fixes.md](fixes.md).

## Step 3: show you're safe to buy from

The question is whether an agent can see a reason to trust this seller over a cheaper one.

1. **Trust facts.** Look for the ones that fit the business. Shop: warranty, returns, who makes or sells it, real reviews. Software: named customers, security, terms, who is behind it. Service: license or insurance, named clients, years in business.
2. **Claims.** Take the 3 to 5 claims a buyer would base the choice on (usually the headline, the line under it, and the feature headings). Is there a real number, a named customer or a source next to each?

**Pass:** at least 2 trust facts that fit, and most main claims have proof. **Fix:** otherwise.

Don't tell the owner that adding quotes or statistics will get them cited. Newer tests don't show that. The point is trust.

Numbers inside screenshots, sample data and interface mock-ups are not proof.

**Facts that disagree.** The audit puts return windows, warranties, trials and shipping limits that differ between pages in `disagree`. Prices you check yourself: compare the price on the product or pricing page with every other page that mentions it, old posts and FAQs too. Most wrong things AI says about a company start on an old page of its own. Put each one in `facts` with the pages and one sentence to use everywhere. You can't tell which number is right? Write `"use": "ASK THE OWNER: 14 or 30 days?"`. A real difference (sale items, another product) is not a conflict: write `{"fact": "Returns", "ignore": true}`.

## Step 4: get on the "best X" lists

Open the pages the answers cited, most cited first, until you have read 5 to 10. No answers yet? Search the web for each question and open the lists, reviews, videos and forum answers on the first page of results. That is a stand-in for what assistants read, so say so.

For each page note: address, which brands it names, is this business on it, are its price and description right. Lists, reviews of one product and how-to pages all count. Put it in `pages`. Only list a page you opened. If a page won't open, leave it out and say so.

**Pass:** the business is on at least 2 of them and the facts are right. **Fix:** otherwise.

## Why AI picks your rival

Take the rival that wins the question closest to what this business sells, at about the same price. It may not be the one picked most. No answers yet? Take the one the lists name most for the same job. Compare what an agent can see, row by row:

| Row | Where to look |
|---|---|
| Tested by, on a list | The pages the answers cited |
| Reviews | Their product page: how many, what score |
| Price, stock, returns, warranty | In the text of the page, or hidden in a script or one click away |
| The buyer's exact job | Do they have a page or a section for it? |
| Specs the answers repeat | Look at what the answers praise. Is yours on the page? |

**What AI says against it.** Read the answers that pick this rival. They list its flaws ("no remote", "hard to move"). Count how many answers say each one, and put the ones said at least twice in `against`. Then look at the 1 to 3 star reviews on public review pages and at "[rival] alternative" threads. Group the complaints, count them, and name no reviewer. Keep only what this business really solves. If you can't tell, ask the owner.

**Their own comparison page.** If the business has a "us vs them" page, answer the buyer's question using only that page. List every fact it gives about a rival and not about the business. A page with the rival's price and not yours sells the rival.

Open their page today. Keep the 4 to 6 rows where you differ, and link the source. Then write the `opening`: something true about this business that the rival leaves out. Say "likely reason", never "the reason". Nobody outside the AI company can see why it picked.

## Step 7: send an agent to buy from you

**Ask.** Use the saved answers to the first 5 questions. Being named and not picked is a separate result, so say both. Don't read meaning into the position: assistants rarely give the same list twice.

**Buy.** Walk the site as a customer: landing page, product or plan, cart, checkout or sign-up. Use a browser tool if there is one, and press the buttons: a buy button that does nothing looks fine in the text, and it fails step 6. Stop at the first form that asks for an email, an address or a card, and type nothing into it. A checkout that lets a guest get that far counts as reached. Write down each place you got stuck, in order.

**Pass:** named in at least half of the answers, and the walk reached the checkout. **Fix:** either half failed. **Check:** a half wasn't run and nothing failed.
