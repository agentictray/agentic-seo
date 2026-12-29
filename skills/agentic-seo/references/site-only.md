# Ask the site, and only the site

An assistant that already found this business still has to answer the buyer's next question from its pages. This test shows which answers are there, and which are MISSING. It's outside the score.

## Pick the sets that fit

| Set | For | Asks about |
|---|---|---|
| `shop` | A store | Shipping cost and date, days to return, opened items, who pays the return, cancelling an order |
| `buyer` | Software and services | Total price, limits, what it works with, money back, who should not buy it |
| `company` | Anyone selling to companies | Price at their size, a monthly spending limit, AI training on their data, a log, security papers, paying by invoice, leaving |
| `customer` | Subscriptions | A smaller plan, pausing, paying yearly, cancelling, what happens to the data |

```
python3 SKILL_DIR/scripts/site_only.py questions shop --site https://mystore.com
```

It prints the set's name and a prompt. Selling to companies? Swap "our size" for a real one ("40 people"). Change a question that makes no sense for this business, and say you did.

## Run it

1. Give the prompt to a fresh context: a new subagent, or a new chat. It must know nothing about this work. One run for each set is enough, because the script checks every quote.
2. No fresh context? Read the pages yourself and copy the sentences. The check below still works. Add `"read_by": "the agent that ran this"` next to `answers`, so the report says it.
3. Save the answers in `agentic-seo/site-answers.json`:

```json
{
  "answers": [
    {"set": "After the sale", "question": "How many days do I have to send it back?", "quote": "You have 30 days to return it.", "url": "https://mystore.com/policies/refund-policy"},
    {"set": "After the sale", "question": "Can I return it if I opened it?", "quote": "MISSING"}
  ]
}
```

4. Check them:

```
python3 SKILL_DIR/scripts/site_only.py check
```

It opens each page and looks for the sentence, word for word. The report then shows:

- **YES**: the page says it, and AI may read the page.
- **MISSING**: no sentence, or the one given isn't on that page.
- **BLOCKED**: robots.txt keeps AI off that page. The script obeys it too, so it can't check the sentence: open the page and compare it yourself. Shopify stores: look at `/policies/`.
- **HIDDEN**: it only shows up after JavaScript runs.
- **CHECK**: the page didn't open for the script. Open it yourself.

A quote can be real and still not answer the question ("Shipping is calculated at checkout" is not a cost). Then write MISSING.

## Fix it

Write `fixes/missing-answers.md`: one line for each MISSING and each BLOCKED, in the order a buyer asks, with the page it belongs on. For BLOCKED, copy the sentence to a page AI can open.

```
Shipping: ASK THE OWNER: cost and days, for each country. Put it on every product page, under the price.
Opened items: ASK THE OWNER: yes or no.
```

Never fill in a policy they didn't give you. Don't suggest a page that makes leaving harder: the customer's assistant reads that one too.

**A smaller plan, a pause, a limit on spending.** Some of these are business decisions, not text. If the product has none, write "You don't offer this" and leave the choice to them.

## The headline, with the name hidden

Can a stranger's AI tell what this business sells, from the top of the page alone?

```
python3 SKILL_DIR/scripts/site_only.py headline mystore.com --hide "Product name"
```

It takes the name out and prints a prompt. Is part of the name still in there? Run it again with another `--hide`. Then:

1. Give it to 3 fresh contexts.
2. For each, compare the three answers with what's true. `right` lists the ones it got right: `sells`, `for`, `costs`. "Can't tell" is never right.
3. Write a better headline, 25 words at most, only with facts from the site: what it is, who it's for, the price. The site never says who it's for? Write ASK THE OWNER and offer your guess. Test the line the same way before you suggest it.
4. Add both to `site-answers.json`, on one line each with a full stop between the parts, and run `check` again:

```json
"headline": {
  "text": "[name]. Light, solved.",
  "runs": [{"sells": "can't tell", "for": "can't tell", "costs": "can't tell", "right": []}],
  "better": "A desk lamp for people on video calls all day. $129, free shipping in the US.",
  "better_runs": [{"sells": "a desk lamp", "for": "people on video calls", "costs": "$129", "right": ["sells", "for", "costs"]}]
}
```

No fresh context? Put `text` and `better` in the file and leave `runs` empty. The report says "Not tested yet". Give the person the printed prompt to paste in 3 new chats, and say that your line is untested too.

3 answers from one day is a small test. Say "0 of 3 could tell", never a percentage.
