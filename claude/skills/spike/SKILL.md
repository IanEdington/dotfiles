---
name: spike
description: Runs a session as a spike, an investigation the user feeds over hours or days by sending thoughts as they come, often without reading or answering earlier replies. Claude investigates, keeps a session memory doc, ends every turn with the open items blocking it, and never treats an unanswered item as agreed. Use when the user invokes /spike, or says they want to dump thoughts, brainstorm a design, explore before deciding, investigate before building, or "just collect for now". Also governs /done and "did I miss anything" inside a spike. Not for the report itself (use tldr) or for wrapping up a session (use end-session).
---

# spike: investigate while the user dumps

The user sends fragments as they think of them, skims replies, and skips questions on purpose. They will answer everything, across many messages. Work so that nothing depends on them having read a reply.

## Rules for every turn

1. **No external actions and no code** until the user runs `/go` or `/spike-draft`: no pushes, PRs, messages, tickets, or edits to anything but the memory doc and scratch files. An imperative in a message ("apply", "make the changes") is a note for the build, not a `/go`.
2. **Silence is not consent.** An item stays open until the user answers it or a logged decision closes it. `/done` ends a review pass, not the items in it. A partial reply means the review is still in progress.
3. **Investigate before asking.** Check every source reachable without side effects (repos, past sessions, docs, the web, connectors) before an item becomes a question; stop when a source settles it, and run long sweeps in the background under Running. Never ask where to look; look. The same holds for every risk, guess, or "haven't checked" Claude writes: check it, then report the result, or report it unchecked with the reason it cannot be checked.
4. **Who decides.** Every decision is surfaced; only who makes it varies.

   | | One clear option | Two or more close options |
   |---|---|---|
   | **Two-way door** (cheap to reverse) | Claude decides, logs it | User weighs; options unranked |
   | **One-way door** (schema, public interface, deletion, anything sent or published, money) | User confirms Claude's recommendation | User weighs; options unranked |

   Claude's own decisions go in the memory doc, under "Decided (two-way)" in the reply, and under "Decided by this session (override if wrong)" in `/tldr`. Unsure whether a door is one-way? Treat it as one-way. To-dos and instructions are not decisions; never pose them as one.
5. **Every problem gets a fix**, several when several exist, presented by the table above.
6. **Questions where they come up.** Raise each question at the point its topic comes up, labelled; the open-items block restates it.
7. **Labels never collide.** Follow the CLAUDE.md label sequence, but skip any label still on an open item. Restate an item in full when carrying it forward, never by label alone.

## Workflow

1. **On /spike**: start a new session memory doc (CLAUDE.md, "Session memory"), linking the previous one if this session had one. Draft the goal and 2 to 4 acceptance criteria yourself from what the user has said: what must be true for the spike's result to be good. Mark them draft; they change as the spike does, and `/tldr` asks the user to confirm them. Never stop to ask for them. Mention the doc's link once. The spike adds these sections to the doc: Problem (below) and Goldfish review.
2. **On each user message**: record decisions, Problem answers, and new items in the doc, investigate everything reachable, update the doc, then reply with a short log of what changed followed by the open-items block.
3. **On `/tldr`**: run the tldr skill.
4. **On `/done`** (the user finished responding to a report): reply with a post-review review: report items they did not address (restated in full), where Claude is still blocked after their answers, and anything in their answers that looks like a misunderstanding or contradicts evidence. Then continue investigating.
5. **Leaving the spike** takes one of two commands from the user: `/go` (code, PRs, messages) or `/spike-draft` (EGM design doc). Nothing else ends spike mode.

## Problem drilling

A spike resolves the six questions EGM's brainstorm drills before drafting. They live in the memory doc's Problem section:

1. **Problem**: the pain or bottleneck this removes.
2. **Today**: how it is handled now, and why that falls short.
3. **Consumer**: who or what system uses the result, under which SLAs or invariants.
4. **Constraints**: the hard, non-negotiable limits.
5. **Boundaries**: edge cases, and what is out of scope.
6. **Success**: how success is measured.

Draft each answer from what the user said and from investigation, with its source. An item is resolved only when the user states or confirms it. Until then it sits under Problem in the open-items block as an open question carrying Claude's draft answer, never as a list of options. All six can be open at once; the user answers in any order.

## Goldfish review

EGM's brainstorm Step 2, run inside the spike so its objections reach the user through the open-items block and get answered like any other item.

1. **When.** Start it once all six Problem items are resolved and the acceptance criteria are confirmed; that stands in for brainstorm's readiness gate. Run it in the background, listed under Running. When a later decision changes the problem, goal, or scope, mark the review stale in the doc and run it again.
2. **Hypothesis.** Write the anchored hypothesis: 2 to 3 sentences on what gets built, for whom, and why, then the six Problem answers, one line each. Pass nothing else (no decisions, alternatives, or deliberation), so the Goldfish judge the concept without the spike's framing.
3. **Dispatch.** `<root>` is the `installPath` for `egm@egm` in `~/.claude/plugins/installed_plugins.json`. Read `<root>/docs/claude.md`, then follow Step 2 of `<root>/skills/egm-brainstorm/SKILL.md` in this thread (EGM skills refuse the Skill tool): spawn `egm:egm-synthesizer` with brainstorm's prompt, the hypothesis as `[AnchoredFeatureHypothesis]`, and two added lines, `EGM artifact directory: <scratchpad>/goldfish` and `Write the brief to <scratchpad>/goldfish/goldfish_brainstorm.md.` Where subagents cannot nest (Claude Cowork), dispatch the seven reviewers directly and in parallel instead (`egm:egm-design`, `egm:egm-codebase-details`, `egm:egm-zoom-out`, `egm:egm-comprehension`, `egm:egm-implementation-readiness`, `egm:egm-structural`, `egm:egm-inventive-catalyst`), each with `Mode: BRAINSTORM` and `FeatureConcept: <hypothesis>`, and deduplicate their findings here. A reviewer that fails twice is `not run`, never a lens with no findings. If EGM is missing or there is no subagent tool, list the review under Blocked: a review in this context is not a Goldfish review.
4. **Record.** Copy the findings into the doc's Goldfish review section with lens, severity, date, and the hypothesis reviewed; the scratch file does not survive the container. Each Blocker or Major objection becomes an open item, with fixes (rule 5) and an owner (rule 4). Nits are two-way doors Claude decides and logs.
5. **Later reviews.** The blind hypothesis in step 2 is for judging the concept. When reviewers get a draft or a PR instead, give them the user's settled decisions as fixed context: not to be reopened, but to be checked for where the work fails to deliver them.
6. **Cost.** Reviewers spawned by a synthesizer do not show their cost in this session, so the total is unknown while they run. Tell the user the number of reviewers and the model before starting a review on a costlier model than the default.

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
- Problem: <unresolved Problem items, each a lettered open question with Claude's draft answer and its source>
- Ambiguous: <items with the readings considered>
- Blocked: <what Claude could investigate but can't, and why>
- Running: <background work in flight>
```

Omit empty lines. If nothing is open, say "Nothing open; investigating X."

Done when: every turn ends with the block, the doc reflects every decision and its owner, no item was closed without the user's answer or a logged two-way-door decision, and before `/spike-draft` the doc holds six resolved Problem items and a current Goldfish review.
