# The fix files

Every file is a draft for the owner to approve. Mark each gap `ASK THE OWNER: ...`. Don't fill a gap with a guess.

## robots.txt
The script writes a group that lets the blocked search and user crawlers in and keeps the site's private paths private. Merge it into the live file and remove the older group for the same bots.

Training crawlers (GPTBot, ClaudeBot, Google-Extended) are a separate choice. A site can refuse training and still appear in AI answers. Tell the owner, and let them decide.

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

If two rivals are at the same price, better return terms are a strong reason for an agent to pick one. Suggest it as a business decision, not as text.

## proof.md
| Claim on the page | Where | What to ask the owner for | Rewritten once they answer |
|---|---|---|---|

Then list the trust facts that are missing (warranty, returns, who sells it, real reviews, certifications) and ask which of them are true today. Ask for something they can look up: "How many orders in 2026?", "Which customer can we name?", "What was the time before and after?"

## pages/
One file per missing answer, 3 at most. Title = the buyer's question. First lines = the answer. Then the price, a comparison table where it helps, who it is not for, and the date it was updated. Name rivals fairly, with prices you read today and a link.

## mentions.md
1. Outside pages from point 4, ranked by how many of the 5 questions they came up for. For each: address, how to get on it, what to send.
2. Wrong facts to correct, with the page and the right value.
3. A short review request for real customers. No reward, no script for what to say.

## Purchase blockers (point 6)
Put them in the report, in the order an agent meets them. Then the way to pay that fits the business:

- Shop: guest checkout first. Then a product feed, then Google's UCP where it is available.
- Software: public price and self-serve sign-up. Then an API, an MCP server or a command line tool.
- Data or API sold per call: x402 or machine payments from the payment provider.
- Local or service business: public price and online booking.

If they sell by invite or by sales call on purpose, say what an agent can't do and leave the choice to them. The point still scores as a fix, because it describes what an agent meets.
