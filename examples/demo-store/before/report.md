# northbeam.example (demo store): 0 of 7

Checked on 2026-12-23 with agentic-seo. 3 to check.

## Fix these first

1. **Unblock ChatGPT, Claude and Perplexity in robots.txt** Line 8 keeps all three search bots off every page.
2. **Put your price, stock and returns in the page text** Your $129 price only shows up after JavaScript runs.
3. **Label the 2 checkout boxes** An agent can't tell which one is the email and which is the address.

## The 7 steps

| | Step | Result | What we saw |
|---|---|---|---|
| 1 | Stop blocking them | FIX | Line 8 of your robots.txt blocks ChatGPT search (OAI-SearchBot), Claude search (Claude-SearchBot), Perplexity search (PerplexityBot) on every page we read. |
| 2 | Answer the exact question | CHECK | Not checked yet. Ask your agent to write 5 questions your buyers ask, then find the page that answers each one. |
| 3 | Show you're safe to buy from | FIX | You say "world-class", "loved by thoughtful people everywhere" and "industry-leading", with nothing behind them. No warranty. No return policy. |
| 4 | Get on the "best X" lists | CHECK | Not checked yet. Ask your agent to search those questions and see which lists name you. |
| 5 | Put returns next to the price | FIX | No price in the text an agent can read. /products/arc-lamp.html doesn't say if it's in stock. /products/arc-lamp.html doesn't show your return policy. |
| 6 | Let agents check out as a guest | FIX | 2 boxes on /cart.html have no label: Email, address. An agent has to guess what goes where. |
| 7 | Send an agent to buy from you | CHECK | Not checked yet. Ask your agent to run each question 3 times in new chats, then walk to your payment page. |

## Your fixes, already written

- [product-facts.md](fixes/product-facts.md)
- [proof.md](fixes/proof.md)
- [robots.txt](fixes/robots.txt)
- [structured-data.html](fixes/structured-data.html)

This shows what an agent can read and do on your site. Nobody can promise you a ranking or a sale.
