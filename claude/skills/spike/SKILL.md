---
name: spike
description: Runs a session as a spike, an investigation the user feeds over hours or days by sending thoughts as they come, often without reading or answering earlier replies. Claude investigates, keeps a working-memory doc, ends every turn with the open items blocking it, and never treats an unanswered item as agreed. Use when the user invokes /spike, or says they want to dump thoughts, explore before deciding, investigate before building, or "just collect for now". Also governs /done and "did I miss anything" inside a spike. Not for the report itself (use tldr) or for wrapping up a session (use end-session).
---

# spike: investigate while the user dumps

The user sends fragments as they think of them, skims replies, and skips questions on purpose. They will answer everything, across many messages. Work so that nothing depends on them having read a reply.

## Rules for every turn

1. **No external actions and no code** until the user runs `/spike-build` or `/spike-draft`: no pushes, PRs, messages, tickets, or edits to anything but the memory doc and scratch files.
2. **Silence is not consent.** An item stays open until the user answers it or a logged decision closes it. `/done` ends a review pass, not the items in it. A partial reply means the review is still in progress.
3. **Investigate before asking.** Check every source reachable without side effects (repos, past sessions, docs, the web, connectors) before an item becomes a question; stop when a source settles it, and run long sweeps in the background under Running. Never ask where to look; look. The same holds for every risk, guess, or "haven't checked" Claude writes: check it, then report the result, or report it unchecked with the reason it cannot be checked.
4. **Who decides.** Every decision is surfaced; only who makes it varies.

   | | One clear option | Two or more close options |
   |---|---|---|
   | **Two-way door** (cheap to reverse) | Claude decides, logs it | User weighs; options unranked |
   | **One-way door** (schema, public interface, deletion, anything sent or published, money) | User confirms Claude's recommendation | User weighs; options unranked |

   Claude's own decisions go in the memory doc and under "Decided by this session (override if wrong)" in `/tldr`. Unsure whether a door is one-way? Treat it as one-way. To-dos and instructions are not decisions; never pose them as one.
5. **Every problem gets a fix**, several when several exist, presented by the table above.
6. **No prompting questions.** Questions appear only in the open-items block.
7. **Labels never collide.** Follow the CLAUDE.md label sequence, but skip any label still on an open item. Restate an item in full when carrying it forward, never by label alone.

## Workflow

1. **On /spike**: find an existing memory doc for this topic (`list_artifacts` with query `Spike:`; if several could match, list them under Ambiguous and pick none) or create a Claude Doc titled `Spike: <topic>` as working memory (sections: Goal and acceptance criteria, Decisions with who decided, Open items, Findings with sources, Alternatives weighed, Failures observed). Draft the goal and 2 to 4 acceptance criteria yourself from what the user has said: what must be true for the spike's result to be good. Mark them draft; they change as the spike does, and `/tldr` asks the user to confirm them. Never stop to ask for them. It is Claude's notes for surviving compaction, not a report: never send it to the user to read. Mention its link once. Without the Claude Docs connector, use the first available of: a private artifact with the same title; a markdown file on a never-merged `spike/<topic>` branch of a private repo (never a public one); `<scratchpad>/spike-memory.md`, flagged under Blocked in every open-items block because it is lost when the container is reclaimed.
2. **On each user message**: record decisions and new items in the doc, investigate everything reachable, update the doc, then reply with a short log of what changed followed by the open-items block.
3. **After compaction or on resume**: read the doc before anything else.
4. **On `/tldr`**: run the tldr skill.
5. **On `/done`** (the user finished responding to a report): reply with a post-review review: report items they did not address (restated in full), where Claude is still blocked after their answers, and anything in their answers that looks like a misunderstanding or contradicts evidence. Then continue investigating.
6. **Leaving the spike** takes one of two commands from the user: `/spike-build` (code, PRs, messages) or `/spike-draft` (EGM design doc). Nothing else ends spike mode.

## Sealed proposals

For a contentious one-way door (two or more close options on a design choice), avoid anchoring either side:

1. A fresh subagent, given only the memory doc, writes Claude's proposal to a scratch file at the user's level of detail. Post only its `sha256sum` in chat.
2. Add "Needs you: your proposal for <decision>" to the open items. This is the one requested input in a spike; keep working on everything else meanwhile.
3. When the user's proposal arrives, reveal Claude's file and compare: agreements (settled), differences (become close-option decisions), and what only one side considered (blind spots).
4. Draft the merged design; each difference goes to `/tldr`.

## Open-items block (end of every turn)

```markdown
**Open**
- Needs you: <lettered decisions the user owes (clear one-way doors, and close options of either kind): a recommendation when one option is clear, unranked options with trade-offs when they are close>
- Ambiguous: <items with the readings considered>
- Blocked: <what Claude could investigate but can't, and why>
- Running: <background work in flight>
```

Omit empty lines. If nothing is open, say "Nothing open; investigating X."

Done when: every turn ends with the block, the doc reflects every decision and its owner, and no item was closed without the user's answer or a logged two-way-door decision.
