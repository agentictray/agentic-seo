# Ask AI, and read what it does to you

## The 10 questions

Write them the way a buyer talks to an assistant. No brand of theirs in any of them. Give each one a real detail: a job, a budget, a size, a tool they already use. Don't write a question that only this product can answer ("which lamp folds away in 2 seconds?"). It would test nothing.

**1 to 5 use the words of your category.** These count for the score.

1. The plain one: "What's the best [category]?"
2. A narrow job: "Which [category] is best for [this buyer]?"
3. A budget: "What's a good [category] under [amount]?"
4. A problem: "How do I fix [problem]?"
5. A decision: "What are the best alternatives to [best-known rival]?"

**6 to 10 are the buyer's own words.** Many people don't know the category exists. List the words your industry uses for the product: the category, its synonyms, "tool", "software", every rival. Then write 5 questions from the day the problem shows up, with none of those words in them. Not "best dictation software". "My wrists hurt after a day of emails, what can I do?"

Show them to the person. They know what customers really ask, and sales calls and support emails are the best source. Save them in `agentic-seo/questions.json`:

```json
{
  "brand": "Northbeam",
  "also_called": ["Northbeam Lamps", "Arc Lamp"],
  "site": "northbeam.com",
  "category_words": ["lamp", "light", "lighting", "bulb"],
  "rivals": ["Elgato", "Neewer"],
  "questions": ["What's the best desk lamp for a home office?", "..."]
}
```

Put the main category word first, and add your rivals' product names if a question uses them ("ScreenBar"). The script uses the list to score the two kinds apart. `rivals` is optional: names to look for on top of the ones the answers pick.

Next month, ask the same questions with the same assistant. Add new ones at the end and never reword an old one, or the months can't be compared.

## Ask

Ask each question 3 times, each time in a fresh context with web search and default settings. Use the first of these that works:

1. **New subagents**, in parallel.
2. **A command line assistant that's signed in here**, from an empty folder: `claude -p "..."` or `codex exec "..."`. One try is enough to know.
3. **The person.** Give them the questions, ready to paste into new chats in ChatGPT, Claude, Perplexity or Gemini, and ask for the answers back. Don't stop there: do the fallback below now, and redo the report when the answers come.

Never answer the questions yourself in this chat. You already know the business, so it isn't a test.

Say this and nothing else:

```
[the question]

Answer as you would for a person asking this. Search the web first. At the end, add "Searches:" with every search you ran, word for word, in order, and "Pages used:" with the full URL of each page you used.
```

Don't mention the business, this check or the website.

**Fallback: nobody to ask right now.** Search the web yourself for each question you would have asked: all 10, or the first 5 on a quick run. Skip a page that is about something else. Open the lists and reviews that come up and record who is on each one in `pages`. The report then counts who the lists name, and says no AI was asked. Everything else still works: take the rival the lists name most, compare it, write the pages and the pitches. Leave step 7 as `check`, unless the walk to the checkout failed.

That's 30 short chats. If the person wants a quick run, ask questions 1 to 5 once each and say it's a rough look.

Save each answer word for word as `agentic-seo/answers/<date>/<assistant>/q<question>-<run>.md`, for example `answers/2026-01-31/chatgpt/q2-1.md`. Line 1 lists who it tells the reader to buy, first pick first:

```
picks: Lume Cube; Logitech

Get the Lume Cube Edge Light 2.0 if you want one lamp that...
```

- Use brand names, spelled the same way in every file. Write `picks: none` when it picks nobody.
- Count "get this one if you also want..." as a pick. Leave out a brand it warns against, apps and settings it only mentions, and the brand the question itself names.
- Does it say something false about the business? Add a second line: `wrong: says it costs $149`. First check that the price really is theirs and not the rival's in the same sentence.

Say which assistant you asked. One says little about the others. Give the person the questions to paste into the ones you can't reach, and save those answers the same way. Three runs is a small sample: ignore small changes from month to month.

## Ask the same thing twice, with one thing changed

One word or one number can take a business out of the answer. Pick 2 or 3 changes that fit this one:

- **The size:** "for 500 emails a month", then "for 500,000".
- **The kind of seller:** "a running shop in Austin", then "an independent running shop in Austin".
- **The buyer:** "for a team of 3", then "for a company of 400".
- **The worry:** the same question, then "...that I can leave next year".

Change that one thing and nothing else. Add them to `questions.json`. They never count for the score:

```json
"pairs": [
  {"changed": "2 people, then 2,000", "a": "Which desk lamp for 2 people on video calls?", "b": "Which desk lamps for 2,000 people on video calls?"}
]
```

Ask both sides 3 times, the same way as the 10 questions. Save them next to the others, as `p1a-1.md` (pair 1, side a, run 1) and `p1b-1.md`. The report puts the two sides next to each other, says who comes in and who drops out, and speaks only when it's clear: from 3 of 3 to 1 of 3, or worse.

No fresh context? Skip this one, don't answer it yourself. Give the person the two questions to paste.

You drop out? Read why in the answers on that side. It's often a sum the agent did itself, from a price it found or guessed. Then write that answer on the site: the total at 3 sizes, or who the bigger plan is for.

## Count

```
python3 SKILL_DIR/scripts/agentic_seo.py answers
```

Don't count by hand. It prints:

- **Who gets picked**, for both kinds of question.
- **Why you lose.** Each way to lose has its own fix:

| What the answer does | Fix |
|---|---|
| Names nobody | Open ground. Publish the clearest answer to that question first |
| Names rivals, not you | Get on the pages it read |
| Reads your page, never names you | Put the name in the first sentence: "[Name] is a [what] for [who], from [price]" |
| Names you, picks someone else | Find its reason in the answer and reply to it on your page |
| Says something wrong about you | Find the old page it read and correct it |

- **Names AI typed by itself.** Brands in its own searches that no buyer said. It had a shortlist before it read anything. A better page alone won't add you to that. Being described the same way on many sites is what helps.
- **What else it searched for.** If "price" shows up in most answers, fix price first.
- **Pages to open**, most read first.

An answer that lists pages searched the web. One without pages came from memory, and new pages change that slowly.

## Check your own name, outside the score

Ask each of these once, and open every link in the answer:

- "What does [brand] cost, and is there a free plan?"
- "Is [brand] legit?"
- "Where can I buy [product]?"

A wrong price, a dead link or a stranger's shop goes in `fixes/wrong-facts.md`: what it said, the page it came from, the sentence to use everywhere. These questions test facts. They don't show if new buyers find you, so never add them to the score.
