---
name: tldr
description: Writes the full status report the user reviews when they have lost track of a long session: what's left, what changed, where managed sessions stand, the decisions they owe, what Claude decided on their behalf, what Claude assumed, where it is least confident, and what they might be missing. Use when the user invokes /tldr or writes "tldr", "tl;dr", "I've lost track", "where are we", "what's left", "where are the workers", "what decisions do I need to make", "what am I missing", or "I haven't read everything". Not a summary of the chat and not a session wrap-up (use end-session); for the reply to /done, see spike.
---

# tldr: the report the user reviews

The user has not read most of the session and will answer this report in pieces over several messages. Build it so each item can be answered alone, by letter.

Write in the third person ("this session decided"), not "I". The context that did the work defends it; the distance counters that.

## Steps

1. **Refresh before writing.** Re-read the session's memory doc if there is one. Re-run any cheap check behind a claim of state (git status, CI, a query). Investigate anything still answerable without side effects, including every risk and assumption the report will name; a report item that Claude could have resolved itself is a failure.
2. **Collect managed sessions.** A managed session works for this one and reports back to it: an `/orchestrate` worker, or a controller's worker, reviewer, or auditor. Leave out tangents, even when a session list shows them.
   - Start from the record: the memory doc's table, or for a controller the `Run state` PR body, which also holds workers a previous controller started. Add any the record lacks from `list_sessions` (`linked: true` on desktop, `children: true` in the cloud), reading every page.
   - List only this session's own managed sessions; each answers for any it started.
   - A session's last report is a claim, often stale. Check its PR, CI, and issue before repeating it.
   - Answer what this session can answer; only decisions the user must make reach the report.
   - Don't message a session or wait on one for the report. If its state can't be read, say so.
3. **Attribute each change** to this session, a managed session (named), or elsewhere, from commits and the working tree, not from memory.
4. **Inventory**: the original intent in one line; every decision with who made it (user or session) and whether it is a one-way door; every assumption made rather than asked.
5. **Drop** items the user already closed or a logged decision closed; nothing else. Restate carried items in full; never cite an earlier label alone.
6. **Write the report** in the shape below. Labels continue the session's sequence and skip any label still on an open item.
7. **Check**: every lettered item is a real decision the user owes (a clear one-way door, or close options of either door type; not a to-do), carries a recommendation only when one option is clearly ahead (otherwise unranked options with trade-offs), and names the artifact it is about. Clear two-way doors go under "Decided by this session". Cut anything that fails.

## Shape

```markdown
<Verdict: one line, the state, acceptance criteria met (n of m), and the count of decisions owed.>

## Goal and acceptance criteria
<The current goal and criteria, each marked met / not met / unconfirmed. Ask the user to confirm any that changed.>

## Decisions you owe
<letter>) **<Decision as a question, naming the managed session it came from, if any.>** Either "Recommend <option>: <why it is clearly ahead>", or, when options are close, unranked:
- <option>: <what it costs, what it buys>
- <option>: <what it costs, what it buys>

## What changed
| What | Previously | Now | Checked |
|---|---|---|---|
| <behaviour, not files; "(new)" if since the last report; the managed session that did it, if any> | <or "Did not exist"> | <what happens now> | ran / inferred / assumed |

<Failed, skipped, or changed elsewhere: one line each.>

## Managed sessions
<n running, n waiting on you, n done, n unreadable>

| Session | State, as checked | Waiting on |
|---|---|---|
| <link, issue or PR> | <merged / PR open, CI passing / building / stuck> | <you: label / this session / nothing> |

<Done sessions share one line, except any that left a limitation or an unmet "Done when" item.>

## Decided by this session (override if wrong)
- <two-way-door decision, or a plan approved or PR merged for a managed session>: <reason>.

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

An empty section gets one line saying so, except Managed sessions, which is left out when there are none. What changed covers the whole session, and small edits share a row. Lead with the decisions; keep the whole report short enough to answer between meetings.

Done when: every open item in the session appears exactly once, every decision owed is either recommended or laid out as close options, every managed session is counted once, and nothing closed by the user is re-listed.
