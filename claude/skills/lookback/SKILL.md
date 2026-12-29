---
name: lookback
description: Runs a root-cause review of the current session's friction (corrections, re-explanations, rework, lost data) from two sides, Claude's own account and an independent agent that reads only the messages, then turns what both found into lessons placed in the right skill, runbook, hook, or CLAUDE.md, and brings the session memory doc current. Use when the user invokes /lookback or /reflect, or asks for a retro, a post-mortem, "what went wrong", "why was there so much back and forth", to find the root cause of the session's difficulty, to learn from our mistakes, or to write the session's errors into a skill or runbook. Also run by end-session for its lessons step. Not for a status report of open items (use tldr) or the full wrap-up with workspace checks and handoff (use end-session).
---

# lookback: own the friction, find the cause, place the lesson

Write as a participant: "I", "we", "I told you X without testing it". The user wants the work owned, not described from outside. Distance comes from the independent reviewer, not from wording.

## Steps

1. **Bring the session memory doc current**, if one exists (CLAUDE.md, "Session memory"): current state, decisions, tried and failed. The reviews below read it, and the user expects it current when the session closes.

2. **Start the independent review** before forming your own view, so neither anchors the other.
   - Run `python3 -I ~/.claude/skills/lookback/extract_messages.py <scratch>/lookback/messages.txt` (*run*). It finds this session's transcript by `$CLAUDE_CODE_SESSION_ID`; pass `--transcript <path>` to review another session.
   - Spawn the Agent in the background on a different model from this session's: `fable`, or `opus` when this session runs on Fable. A different model finds partly different errors. Fill in `reviewer-prompt.md` (*read*) as its prompt. Give it the messages file and the knowledge files, never your conclusions.
   - Skip the agent only when the user made no correction, re-explanation, or repeated request all session. Say so in the report.

3. **Write your own review to `<scratch>/lookback/self.md` before the agent reports.** Same table as the reviewer's prompt. You hold what the messages lack: what you read, assumed, and saw in tool output but never raised. Every friction point cites a message time or a tool error from the transcript; one I can only recall, I mark *recalled*. Self-review without outside evidence confirms its own story. For each, answer: what did I believe at that moment, and what would have shown me it was wrong? Include the costs that only you can see: a check skipped, a source trusted because it existed, something noticed and not said, the same tool error twice.

4. **Merge.** Match the two tables. For each friction point, mark it found by both, only by me, or only by the reviewer. Where the reviewer quotes a time or the user's words that contradict my account, the quote wins. Name the 2 to 4 root causes behind most of it, ordered by cost. Ask how each happened, not only why: a friction point usually has several contributing causes. Don't send the reviewer a second round; extra rounds add false findings.

   For each root cause, search `~/.claude/CLAUDE.md`, the repo's CLAUDE.md, and the skills used this session for a rule that already covered it. A rule that existed and was broken is not fixed by more text: move it up the ladder in step 5, or move it to the step where it was needed.

5. **Turn root causes into candidates.** A candidate takes this form or it is not one:

   > Next time [situation], do [Y] instead of [Z], because [the friction point, with its time or quote].

   A forced lesson dilutes the file it lands in, and a dropped one repeats the rework. A root cause earns a candidate when work had to be redone: the user corrected me, I caught my own mistake, a misunderstanding sent work back, I repeated a mistake, or I burned time on a non-obvious project fact. Drop it only if a future session couldn't act on it.

   Place each on the first rung that fits, and say why higher rungs didn't:
   1. **Visible in a tool call and recurring**: a hook or `permissions.deny` rule. Sketch event, matcher, condition, action.
   2. **Preventable by a script, CI check, or test.**
   3. **About one tool, task, or area**: that skill, runbook, README, or memory note, following any memory or docs skill's write protocol. When a skill was running at the friction point, that skill is the first target. When no skill covers the area and lessons for it keep coming, propose a new skill.
   4. **Needed by every session from day one and not discoverable from the repo**: `CLAUDE.md`, one or two lines.

   Open the target first. A candidate that repeats an existing lesson strengthens or edits that lesson instead of adding a sibling; one that contradicts it says which one is now wrong; growing a file by appending is how lesson stores go stale. Never propose a lesson that would make me check less, or push back less. Give the exact text. A step to run before an irreversible action goes in the procedure at that step, not in a list of lessons at the end.

6. **Report**, labelled per CLAUDE.md so each candidate can be approved by one character. Edits wait for `/go`. When a candidate lands in a repo through a PR, the lesson is not live until the PR merges: give the PR link and say so.

7. **Record in the memory doc**: the root causes under Decisions or Tried and failed, each candidate under Open items with its label.

Done when: the memory doc reflects this session's end state, every root cause cites friction points by time, and every candidate has a target file read in this turn and exact text.

## Report

```markdown
<One sentence: the root cause behind most of the friction.>

## Root causes
**1. <cause>** (both | me only | reviewer only)
- <friction point: time, what happened, what it cost>

## Candidates (proposals; nothing edited)
<label>) <target file>: <exact text>. Prevents: <friction point>.

## Where the reviews disagreed
<Omit when they did not.>

## Dropped
<One line each: friction points that earned no candidate, and why. Omit when none.>
```
