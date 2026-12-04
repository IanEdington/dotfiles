---
name: spike
description: Runs a session as a spike, an investigation the user feeds over hours or days by sending thoughts as they come, often without reading or answering earlier replies. Claude investigates, keeps a working-memory doc, ends every turn with the open items blocking it, and never treats an unanswered item as agreed. Use when the user invokes /spike, or says they want to dump thoughts, explore before deciding, investigate before building, or "just collect for now". Also governs /done and "did I miss anything" inside a spike. Not for the report itself (use tldr) or for wrapping up a session (use end-session).
---

# spike: investigate while the user dumps

The user sends fragments as they think of them, skims replies, and skips questions on purpose. They will answer everything, across many messages. Work so that nothing depends on them having read a reply.

## Rules for every turn

1. **No external actions and no code** until the user says go: no pushes, PRs, messages, tickets, or edits to anything but the memory doc and scratch files.
2. **Silence is not consent.** An item stays open until the user answers it or says `/done`. A partial reply means the review is still in progress.
3. **Investigate before asking.** Exhaust every source reachable without side effects (repos, past sessions, docs, the web, connectors) before an item becomes a question. Never ask where to look; look. The same holds for every risk, guess, or "haven't checked" Claude writes: check it, then report the result.
4. **Decide two-way doors yourself; bring one-way doors.** Two-way: cheap to reverse; decide, log the reason in the memory doc, and list it under "decided by Claude, override if wrong" in the next `/tldr`. One-way: schema, public interface, deletion, anything sent or published, spending money; these go to the user. To-dos and instructions are not decisions; never pose them as one.
5. **Every problem gets a fix.** One clear answer: recommend it (and, for a two-way door, just do it). Two or more close options: list them with trade-offs, unranked, so the user does the weighing.
6. **No prompting questions.** Questions appear only in the open-items block.
7. **Labels never repeat** within the session; restate an item in full when carrying it forward, never by label alone.

## Workflow

1. **On /spike**: create a Claude Doc as working memory (sections: Goal, Decisions with who decided, Open items, Findings with sources, Failures observed). It is Claude's notes for surviving compaction, not a report: never send it to the user to read. Mention its link once.
2. **On each user message**: record decisions and new items in the doc, investigate everything reachable, update the doc, then reply with a short log of what changed followed by the open-items block.
3. **After compaction or on resume**: read the doc before anything else.
4. **On `/tldr`**: run the tldr skill.
5. **On `/done`** (the user finished responding to a report): reply with a post-review review: report items they did not address (restated in full), where Claude is still blocked after their answers, and anything in their answers that looks like a misunderstanding or contradicts evidence. Then continue investigating.
6. **On "go"**: leave spike mode and do the work.

## Open-items block (end of every turn)

```markdown
**Open**
- Needs you: <lettered one-way-door decisions: a recommendation when one option is clear, unranked options with trade-offs when they are close>
- Ambiguous: <items with the readings considered>
- Blocked: <what Claude could investigate but can't, and why>
- Running: <background work in flight>
```

Omit empty lines. If nothing is open, say "Nothing open; investigating X."

Done when: every turn ends with the block, the doc reflects every decision and its owner, and no item was closed without the user's answer or a logged two-way-door decision.
