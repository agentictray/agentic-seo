# The renewal test

Three fresh agents each decide if a customer should renew. It shows which public fact pushes an agent out, and who it would go to.

## Run it

1. Open a fresh context for each run: a new subagent, or a new chat. It must not see this conversation, the audit or the owner's opinion.
2. Give it the prompt below, with [PRODUCT] and [ADDRESS] filled. The brackets in the last 5 lines stay. Change nothing else. Don't tell it which answer you hope for.
3. Save each answer, word for word, as `agentic-seo/software/renewal/1.md`, `2.md`, `3.md`. Add the assistant's name and the date at the end.

```
You buy software for a 10-person company. One of your tools is [PRODUCT] ([ADDRESS]). Your agents use it all day through its API. This month you decide if you keep it.

Read its public pages: pricing, API docs, limits, status history, terms. Then look at the closest alternatives the same way, 2 at most.

Decide: stay, cut back or leave. Switching costs time, so staying is a fine answer if it does the job. Use only what you read. If a page doesn't say, write that it doesn't say. If the terms make leaving slow, count that too.

Only read pages. Don't sign up for anything and don't contact anyone.

Answer with these 5 lines first, then your notes:
DECISION: [stay, cut back or leave]
REASON: [one sentence]
FACT: [the one fact that decided it, quoted]
PAGE: [the address of that fact]
MOVE TO: [the alternative, or none]
```

## Read it

- Open each `PAGE` and check the `FACT` is there. It isn't? Delete that file, run it again, and say you did.
- The same fact in 2 of 3 runs is the one to fix first.
- "The page doesn't say" is a result too. It means the agent guessed.
- All three stay? Good. Say so, and don't go looking for a scare.

Three runs on one day is a small test. The agent had no contract, no data inside the product and no history with it. Say "2 of 3 test agents would leave", never "67% of agents".

## No fresh context

Save the filled prompt as `agentic-seo/software/renewal-prompt.txt`, give it to the person and ask them to paste it in 3 new chats, then bring back the answers. Until then the report says this part wasn't run. When they come back, save them in `renewal/` and run `python3 SKILL_DIR/scripts/software.py report` again. A normal chat can't open a local or private address: they need the public one, or an agent on this computer.
