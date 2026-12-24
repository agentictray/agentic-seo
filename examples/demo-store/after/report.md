# northbeam.example (demo store): 5 of 7

Checked on 2026-12-24 with agentic-seo.

## Fix these first

1. **Send the 3 pitches** AI reads those lists, and you're on none of them.
2. **Ask your buyers for reviews** Lume Cube shows 530. You show none.
3. **Ask AI the same 10 questions on 24 January** New pages take time to show up in answers.

## The 7 steps

| | Step | Result | What we saw |
|---|---|---|---|
| 1 | Stop blocking them | PASS | Your robots.txt lets in all 8 AI bots we check. Your server let in visits named OAI-SearchBot, ChatGPT-User, Claude-User, PerplexityBot. |
| 2 | Answer the exact question | PASS | 4 of the 5 buyer questions now have a page that answers them in its first lines. |
| 3 | Show you're safe to buy from | PASS | You show a 2-year warranty and 30-day returns. You say who makes the lamps. And "cutting-edge" is now "1,000 lumens at 95 CRI". |
| 4 | Get on the "best X" lists | FIX | Still on 0 of the 5 outside pages. The 3 pitches are written, not sent. |
| 5 | Put returns next to the price | PASS | Your price is in plain text on /products/arc-lamp.html: "$129.00, free shipping in the US." Your returns are on /products/arc-lamp.html too: "30-day returns". |
| 6 | Let agents check out as a guest | PASS | Your "Add to cart" button is in the text an agent reads. Every box on /cart.html has a label. |
| 7 | Send an agent to buy from you | FIX | The checkout boxes have labels now. But Claude named you in 0 of 15 answers. Ask again on 24 January. |

## Your fixes, already written

- [structured-data.html](fixes/structured-data.html)

## Free data only you can open

- **Your server log.** The pages ChatGPT, Claude and Perplexity open for a person who is asking right now. Run the script with: log access.log
- **Bing Webmaster Tools, AI Performance.** The searches Copilot ran before it used your pages. Free, and it can import your site from Google.
- **Google Search Console, Generative AI report.** Clicks and views from AI Overviews and AI Mode. Small sites may not see it yet.
- **Ask every new customer.** "How did you first hear about us?" Analytics can't see someone who asked an AI, then typed your address.

This shows what an agent can read and do on your site. Nobody can promise you a ranking or a sale.
