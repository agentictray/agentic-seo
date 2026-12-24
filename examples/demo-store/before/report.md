# northbeam.example (demo store): 0 of 7

Checked on 2026-12-24 with agentic-seo.

## Fix these first

1. **Unblock ChatGPT, Claude and Perplexity in robots.txt** Line 8 keeps all three search bots off every page.
2. **Put your price, stock and returns in the page text** Your $129 price only shows up after JavaScript runs.
3. **Label the 2 checkout boxes** An agent can't tell which one is the email and which is the address.

## The 7 steps

| | Step | Result | What we saw |
|---|---|---|---|
| 1 | Stop blocking them | FIX | Line 8 of your robots.txt blocks ChatGPT search (OAI-SearchBot), Claude search (Claude-SearchBot), Perplexity search (PerplexityBot) on every page we read. |
| 2 | Answer the exact question | FIX | None of your pages answers any of the 5 buyer questions. |
| 3 | Show you're safe to buy from | FIX | You say "world-class", "loved by thoughtful people everywhere" and "industry-leading", with nothing behind them. No warranty. No return policy. |
| 4 | Get on the "best X" lists | FIX | You're on 0 of the 5 outside pages we opened. Rigworthy's guide names Lume Cube "Best for Video Calls". |
| 5 | Put returns next to the price | FIX | No price in the text an agent can read. /products/arc-lamp.html doesn't say if it's in stock. /products/arc-lamp.html doesn't show your return policy. |
| 6 | Let agents check out as a guest | FIX | 2 boxes on /cart.html have no label: Email, address. An agent has to guess what goes where. |
| 7 | Send an agent to buy from you | FIX | Claude named you in 0 of 15 answers. At the checkout, an agent can't tell the 2 boxes apart. |

## Who AI picks

Claude, 5 questions. How many answers pick each one:

|  | 24 Dec |
|---|---|
| BenQ | 6 of 15 |
| Lume Cube | 5 of 15 |
| Xiaomi | 5 of 15 |
| Quntis | 4 of 15 |
| Govee | 3 of 15 |
| You | 0 of 15 |

Ask the same questions again on 2027-01-24. The answers are in [answers/](answers), the counts in [tracker.csv](tracker.csv).

## Why AI picks Lume Cube

On "Which desk lamp makes me look good on video calls?"

|  | Lume Cube | You |
|---|---|---|
| Tested by | [Tom's Guide, July 2026](https://www.tomsguide.com/cameras-photography/lume-cube-edge-light-2-0-review) | Nobody |
| On a list | ["Best for Video Calls"](https://rigworthy.com/guides/best-desk-lamps-for-home-office) | None |
| Reviews | [530, 4.8 of 5](https://lumecube.com/products/edge-light-2-0-black-led-desk-lamp) | None |
| Price | [$149.99 in the text](https://lumecube.com/products/edge-light-2-0-black-led-desk-lamp) | Hidden in a script |
| Video calls | [Its own section](https://lumecube.com/products/edge-light-2-0-black-led-desk-lamp) | Not a word |

**Your opening:** Their product page has no CRI, no color range and no return window. Put yours next to the price.

This is what an agent can see. It's a likely reason, not proof.

## Pages AI reads

Answers = how many of the newest answers cite it.

| Answers | Page | Who's on it |
|---|---|---|
| 5 | [Tom's Guide, best desk lamp](https://tomsguide.com/best-picks/best-desk-lamps) | Names BenQ, not you |
| 5 | [Tom's Guide, Edge Light 2.0 review](https://www.tomsguide.com/cameras-photography/lume-cube-edge-light-2-0-review) | Names Lume Cube, not you |
| 2 | [Rigworthy, best desk lamps](https://rigworthy.com/guides/best-desk-lamps-for-home-office) | Names UPLIFT, BenQ, Lume Cube, not you |
| 2 | [Digital Camera World, Zoom lights](https://www.digitalcameraworld.com/buying-guides/best-lights-for-zoom-calls) | Names Lume Cube, Godox, Razer, not you |
| 2 | [Popular Science, best desk lamps](https://www.popsci.com/reviews/best-desk-lamps) | Names Eppiebasic, BenQ, Dyson, not you |

## Pages to publish, in this order

| | Buyer question | AI picks today | Your page |
|---|---|---|---|
| 1 | I look dark and yellow on video calls. How do I fix my lighting? | nobody yet | [pages/1-dark-on-video-calls.md](fixes/pages/1-dark-on-video-calls.md) |
| 2 | Which desk lamp makes me look good on video calls? | Lume Cube first, 3 of 3 | [pages/2-lamp-for-video-calls.md](fixes/pages/2-lamp-for-video-calls.md) |
| 3 | What's a good dimmable desk lamp under $150? | BenQ first, 2 of 3 | [pages/3-dimmable-lamp-under-150.md](fixes/pages/3-dimmable-lamp-under-150.md) |
| 4 | What are the best alternatives to the BenQ ScreenBar? | Xiaomi first, 3 of 3 | [pages/4-screenbar-alternatives.md](fixes/pages/4-screenbar-alternatives.md) |
| 5 | How do I stop glare on my glasses on video calls? | Comes up in 6 of the 15 answers | Next |

## Pitches to send

1. [Rigworthy, best desk lamps](https://rigworthy.com/guides/best-desk-lamps-for-home-office): 1 pick for video calls: your rival [pitches/1-rigworthy.md](fixes/pitches/1-rigworthy.md)
2. [Digital Camera World, Zoom lights](https://www.digitalcameraworld.com/buying-guides/best-lights-for-zoom-calls): 9 lights, no desk lamp [pitches/2-digital-camera-world.md](fixes/pitches/2-digital-camera-world.md)
3. [Popular Science, best desk lamps](https://www.popsci.com/reviews/best-desk-lamps): 7 lamps, none for video calls [pitches/3-popular-science.md](fixes/pitches/3-popular-science.md)

## Your fixes, already written

- [pages/1-dark-on-video-calls.md](fixes/pages/1-dark-on-video-calls.md)
- [pages/2-lamp-for-video-calls.md](fixes/pages/2-lamp-for-video-calls.md)
- [pages/3-dimmable-lamp-under-150.md](fixes/pages/3-dimmable-lamp-under-150.md)
- [pages/4-screenbar-alternatives.md](fixes/pages/4-screenbar-alternatives.md)
- [pitches/1-rigworthy.md](fixes/pitches/1-rigworthy.md)
- [pitches/2-digital-camera-world.md](fixes/pitches/2-digital-camera-world.md)
- [pitches/3-popular-science.md](fixes/pitches/3-popular-science.md)
- [product-facts.md](fixes/product-facts.md)
- [proof.md](fixes/proof.md)
- [robots.txt](fixes/robots.txt)
- [structured-data.html](fixes/structured-data.html)

This shows what an agent can read and do on your site. Nobody can promise you a ranking or a sale.
