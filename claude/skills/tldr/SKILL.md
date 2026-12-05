---
name: tldr
description: Writes the full status report the user reviews when they have lost track of a long session: what's left, the decisions they owe, what Claude decided on their behalf, what Claude assumed, where it is least confident, and what they might be missing. Use when the user invokes /tldr or writes "tldr", "tl;dr", "I've lost track", "where are we", "what's left", "what decisions do I need to make", "what am I missing", or "I haven't read everything". Not a summary of the chat and not a session wrap-up (use end-session); for the reply to /done, see spike.
---

# tldr: the report the user reviews

The user has not read most of the session and will answer this report in pieces over several messages. Build it so each item can be answered alone, by letter.

Write in the third person ("this session decided"), not "I". The context that did the work defends it; the distance counters that.

## Steps

1. **Refresh before writing.** Re-read the session's memory doc if there is one. Re-run any cheap check behind a claim of state (git status, CI, a query). Investigate anything still answerable without side effects, including every risk and assumption the report will name; a report item that Claude could have resolved itself is a failure.
2. **Inventory**: the original intent in one line; every decision with who made it (user or session) and whether it is a one-way door; every assumption made rather than asked.
3. **Drop** items the user already closed or a logged decision closed; nothing else. Restate carried items in full; never cite an earlier label alone.
4. **Write the report** in the shape below. Labels continue the session's sequence and skip any label still on an open item.
5. **Check**: every lettered item is a real decision the user owes (a clear one-way door, or close options of either door type; not a to-do), carries a recommendation only when one option is clearly ahead (otherwise unranked options with trade-offs), and names the artifact it is about. Clear two-way doors go under "Decided by this session". Cut anything that fails.

## Shape

```markdown
<Verdict: one line, the state, acceptance criteria met (n of m), and the count of decisions owed.>

## Goal and acceptance criteria
<The current goal and criteria, each marked met / not met / unconfirmed. Ask the user to confirm any that changed.>

## Decisions you owe
<letter>) **<Decision as a question.>** Either "Recommend <option>: <why it is clearly ahead>", or, when options are close, unranked:
- <option>: <what it costs, what it buys>
- <option>: <what it costs, what it buys>

## Decided by this session (override if wrong)
- <two-way-door decision>: <reason>.

## Assumptions to check
- <assumption>, load-bearing or not; how to verify.

## Least confident about
- <named artifact or claim>, tagged ran / inferred / assumed.

## If the main decision is wrong
<Past tense: "this failed because ..." for the costliest one-way door.>

## What you might be missing
- <silent assumption, position adopted from the user, or information worth fetching now>.

## Still working on
<One line: Claude's own remaining work and anything running.>
```

An empty section gets one line saying so. Lead with the decisions; keep the whole report short enough to answer between meetings.

Done when: every open item in the session appears exactly once, every decision owed is either recommended or laid out as close options, and nothing closed by the user is re-listed.
