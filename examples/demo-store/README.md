# Demo store: 0 of 7, then 5 of 7

Northbeam is a lamp store we made up, with real problems built in. The rest is real: agentic-seo read the two small sites in [tests/shop-before](../../tests/shop-before) and [tests/shop-after](../../tests/shop-after), and Claude answered 10 buyer questions, 3 times each, with web search on 24 December 2026. It named real lamps, and never Northbeam.

| | Before | After |
|---|---|---|
| Score | 0 of 7 | 5 of 7 |
| Stop blocking them | robots.txt blocked ChatGPT, Claude and Perplexity search | All 8 AI bots can read it |
| Answer the exact question | 0 of the first 5 buyer questions | 4 of 5, each with its own page |
| Show you're safe to buy from | "World-class", "industry-leading" | 2-year warranty, 1,000 lumens, 95 CRI |
| Get on the "best X" lists | On 0 of 5 | Still 0 of 5. The pitches are written |
| Put returns next to the price | Price hidden in a script. The FAQ still said $149, and returns were 14 days on one page and 30 on another | $129.00, stock, shipping and returns in the text |
| Let agents check out as a guest | 2 checkout boxes with no label | Both have one |
| Send an agent to buy from you | Named in 0 of 15 answers | Ask again in a month |

The last 2 need real reviews and real time. A made-up store can't get them, so they stay on "fix".

## Look inside the first run

- [The report](before/report.md), and [what it prints](before/output.txt)
- [All 30 AI answers](before/answers/2026-12-24/claude), word for word
- [The 5 pages to publish](before/fixes/pages)
- [The 3 pitches](before/fixes/pitches). Examples only: nobody sent them
- [The headings, rewritten as buyer questions](before/fixes/headings.md)
- [The other fixes](before/fixes) and the [tracker](before/tracker.csv)

The assistant listed its own searches for questions 6 to 10 only, so the names it typed by itself are counted over those 15 answers.

Then [the report after the fixes](after/report.md).

Prices, reviews and lists were read on 24 December 2026 and will change. None of these brands or sites has anything to do with this project.
