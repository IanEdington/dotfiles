# Async spike workflow for Claude Code sessions

*   **Author:** Ian Edington
*   **Status:** Implemented
*   **Date:** 2026-12-08

## Overview

Global rules in `claude/CLAUDE.md`, three skills (`spike`, `tldr`, `spike-draft`), a `/go` skill, and a hook change how Claude works with a user who thinks out loud asynchronously.

In every session where Ian is the reader:
*   Claude holds every action with side effects until `/go`.
*   Claude raises questions where they come up and restates the open ones in an Open block.
*   Claude decides clear two-way doors itself and lists them.
*   Claude keeps a session memory doc that survives compaction.

A spike adds two things on top: problem drilling and a Goldfish review. Its turns end with what Claude is blocked on. Ian reviews on demand with `/tldr`, closes a review with `/done`, and leaves the spike with `/go` or `/spike-draft`.

## The Problem

Ian sends thoughts to a session as they come, often while working in other sessions. He skims replies and skips questions on purpose, because answering them breaks his train of thought. He does answer everything, but in pieces over several messages, sometimes hours apart.

Sessions assume the opposite: that each reply is read in full and answered point by point. Five failures follow.

1.  **Jumping ahead.** Claude writes code or acts before Ian is ready, including on a message he has only partly sent.
2.  **Silence read as consent.** An item Ian has not answered yet gets treated as agreed. In the session that produced the spike skills, a partial reply to a report was taken as a finished review.
3.  **Asking instead of investigating.** Sessions stop to ask where to look, or ask permission for read-only checks they could run. Seen in 7 of 37 status requests (15 cloud sessions and 22 local CLI transcripts in which Ian asked for status, each confirmed by reading the request and the reply).
4.  **Reports Ian can't answer in one pass.** Reports run past 40 lines (7/37), present to-dos as decisions (7/37), re-list stale items (6/37), and rest on assumptions Ian has to correct (8/37).
5.  **Context lost at compaction.** A session needs Ian to rebuild its context after compaction. In the session that produced `/go`, compaction lost the framing that a spike includes brainstorm's work.

## Goals

*   **No jumping ahead.** No held action until Ian runs `/go`, even when his message reads as a task.
*   **Silence is not agreement.** No item closes without Ian's answer or a logged Claude decision. A partial reply means the review is still open.
*   **No lost questions.** Questions are raised where their topic comes up. A long reply ends with an Open block that restates every open one.
*   **Ian's attention goes to his decisions.** Every decision is surfaced, with its owner set by a fixed rule. Claude's own decisions are listed under "Decided (two-way)".
*   **Investigate before asking.** Before asking, Claude checks what it can reach without side effects. It reports a risk unchecked only with the reason.
*   **Compaction does not cost context.** A session that has a memory doc carries on with its goals, framing, and decisions intact.
*   **Autonomous sessions are unaffected.** Run roles, scheduled tasks, and sessions started by another session behave as before.

## Non-Goals

*   **A memory doc in every session.** Only `/spike` and the 250k-token hook create one.
*   **A classifier that exempts autonomous sessions from the hold.** Added only if run sessions are observed stalling (see Verification).
*   **PreCompact or PostToolUse triggers.** Both observed compactions were manual, so a long autonomous turn passing 250k without a prompt is unproven.
*   **Removing the rules the spike skills duplicate from CLAUDE.md.** Deferred.
*   **Enforcement by a Stop hook** of the Open block.

## Technical Plan

`claude/install` symlinks `~/.claude` to `claude/` for local sessions, and `claude/cloud-setup.sh` copies `claude/` into `~/.claude` for cloud sessions, so both load the same rules, skills, and hooks.

```mermaid
flowchart LR
    S["/spike"] --> L{"each Ian message"}
    L --> I["record in memory doc,\ninvestigate, update doc"]
    I --> O["reply: change log,\nDecided (two-way),\nOpen block"]
    O --> L
    L -->|"/tldr"| T["tldr report,\nanswered by letter"]
    T -->|"/done"| D["post-review review"]
    D --> L
    L -->|"/go"| B["readiness check,\nplan, build, PR"]
    L -->|"/spike-draft"| E["brief, egm-draft"]
```

### Components

| Component | Trigger | Responsibility |
|---|---|---|
| `CLAUDE.md`, Working with me | Every session | Investigate before asking, who decides, hold until `/go`, questions where they come up, Decided (two-way), and the Open block |
| `CLAUDE.md`, Session memory | Every session | When the memory doc exists, its title, fallback, and template, and reading it after compaction |
| `go` | `/go` | Readiness check, end the spike if one is running, plan, build, PR, and verify. The hold comes back when the work is reported done |
| `spike` | `/spike`, "dump", "just collect for now" | Investigation mode: turn rules, problem drilling, the Goldfish review, `/done`, sealed proposals, and the open-items block |
| `tldr` | `/tldr`, "where are we" | Report Ian answers by letter |
| `spike-draft` | `/spike-draft` | Readiness check, brief, and egm-draft |
| `hooks/session-memory.py` | UserPromptSubmit; SessionStart `compact` | At 250k tokens, ask once for the memory doc. After compaction, name the doc to read |

### Hold and `/go`

Before `/go`, Claude does only what has no side effects: reads, searches, read-only commands and tests, the scratchpad, the memory doc, and read-only subagents. Repo and config edits, commits, pushes, PRs, issues, and messages wait. A slash command is the signal because an imperative inside a discussion is ambiguous, and Ian sends messages in pieces.

`/go` runs only when every item is decided in or out:
*   Items come from the memory doc's open-items checklist, or the latest Open block when there is no doc.
*   An item is closed when Ian answered it, or Claude logged it as a two-way decision. It is out when Ian says so.
*   Unconfirmed acceptance criteria count as open.
*   If anything is open, `/go` lists the open items and stops.

The hold comes back when the work is reported done. Review comments on that PR stay in scope.

### Who decides

| | One clear option | Close options |
|---|---|---|
| Two-way door | Claude decides and lists it under "Decided (two-way)" | Ian weighs, unranked |
| One-way door (schema, public interface, deletion, anything sent, money) | Ian confirms Claude's recommendation | Ian weighs, unranked |

Unranked close options follow EGM's reasoning ([google/elephant-goldfish-model#157](https://github.com/google/elephant-goldfish-model/pull/157)): the owner carries the decision's consequences, so Claude does not tilt it. When Claude is unsure whether a door is one-way, it treats it as one-way.

### Session memory

A Claude Doc titled `Session memory: <topic>`, never sent to Ian. It is created in two ways:
*   `/spike` starts a new one, linking the previous one.
*   The hook asks for one at 250k tokens, if none exists.

`/go` writes the goal and framing to it only if it exists, because `/go` also runs in simple sessions that need no doc. Without Claude Docs, the doc is `<scratchpad>/session-memory.md`, flagged in every Open block.

The template has a date on every fact that can go stale:
1.  Goal and intent, with Ian's key asks quoted word for word
2.  Current state
3.  Decisions, with who and why
4.  Tried and failed, with the error
5.  Files and artifacts touched
6.  Open items, as a checklist
7.  Next step

The evidence for the template is mostly vendor practice: Claude Code's compaction summary, Anthropic's progress files, and Factory's probes. The one controlled result is narrow: telling a summary to keep dates raised date preservation from 3.05% to 62.39%. Quoting Ian's asks word for word targets the failure seen here: a paraphrased summary dropped his framing.

`hooks/session-memory.py`:
*   **On a prompt:** it reads usage from the transcript tail. At 250k tokens or more, it injects the instruction once. It re-arms when usage falls below 250k, which happens after compaction.
*   **After compaction:** it scans the full transcript for the most recent tool call, from any connector name, whose input contains `Session memory:`, and takes the doc ID from that call's `minted` result. It falls back to a `Write` of `session-memory.md`. Then it injects "read this doc first", or "no memory doc" when there is none. The transcript is the source because the compaction summary can drop the doc's link.
*   **In run sessions:** both events exit silently when the first prompt starts with one of run-guard's role prefixes.

### Open-items block

In a spike it ends every turn. Elsewhere it ends a reply over about 15 lines, or one where the open items changed. Empty lines are omitted:

```markdown
**Open**
- Needs you: <decisions Ian owes>
- Problem: <unresolved problem-drilling items, with Claude's draft answer>
- Ambiguous: <items with the readings considered>
- Blocked: <what Claude cannot investigate, and why>
- Running: <background work>
```

### Sealed proposals

For a contentious one-way door: a fresh subagent, given only the memory doc, writes Claude's proposal to a scratch file, and Claude posts its `sha256sum`. Ian writes his own without seeing Claude's. The comparison yields agreements, differences (close-option decisions), and blind spots. The hash proves Claude's proposal was fixed before Ian's arrived.

### Labels

Labels follow the CLAUDE.md sequence, wrapping at the end, but skip any label still on an open item. A carried item is restated in full, because a reused label led Claude to act on the wrong item.

## Alternatives Considered

| Alternative | Rejected by | Reason |
|---|---|---|
| `/plan` as the mode name | Claude | Collides with Claude Code's built-in `/plan` |
| Built-in plan mode for investigation | Claude | Read-only blocks writing the memory doc |
| Memory file in the repo or a PR | Ian | Repos hold final state only, and `dotfiles` is public |
| A hook-owned file as the primary memory | Ian | The Claude Doc stays the memory; the hook only finds it |
| A memory doc in every session | Ian | Too costly for short sessions |
| `/go` always creates a memory doc | Ian | `/go` runs in simple sessions that need no doc |
| Imperatives such as "apply" count as `/go` | Ian | Ambiguous inside a discussion; a command is not |
| `/go` builds decided items and skips open ones | Ian | Every item is decided in or out before building |
| The hold comes back on a new topic | Ian | Claude can't see topic boundaries |
| The hold comes back when Ian replies to "done" without objecting | Ian | Counts silence as agreement |
| A classifier that exempts run sessions from the hold | Ian | Deferred until a run session is seen stalling |
| Questions only at the end of a message | Ian | Ian answers topics as he reads |
| Recommending on close options | Ian | Anchors the owner |
| Adapting `egm-brainstorm` as the spike | Ian | It interviews synchronously, one question per turn |
| Claude proposes the first design | Ian | Anchors Ian; replaced by sealed proposals |
| One exit command that picks build or draft | Ian | Ian chooses the exit explicitly |

## Verification

1.  `python3 -m pytest claude/hooks` covers the threshold (below, at, repeated, re-armed), the doc lookup (Claude Doc, scratch file, none), run sessions, and a missing transcript.
2.  After a manual `/compact` in a session with a memory doc, the first reply cites the doc.
3.  After merge, one controller session and one worker session run. If either waits for `/go`, the hold gets a classifier or is reverted.
4.  Given a plain-task first message, Claude replies with a plan and makes no edits until `/go`.
