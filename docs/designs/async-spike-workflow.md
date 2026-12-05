# Async spike workflow for Claude Code sessions

*   **Author:** Ian Edington
*   **Status:** Draft
*   **Date:** 2026-12-05

## Overview

Four Claude Code skills (`spike`, `tldr`, `spike-build`, `spike-draft`) and edits to the global `claude/CLAUDE.md` in `IanEdington/dotfiles` change how a session works with a user who thinks out loud asynchronously. In a spike, Claude investigates instead of asking, keeps its own working memory in a Claude Doc, ends every turn with what it is blocked on, and never treats an unanswered item as agreed. The user reviews on demand with `/tldr`, closes a review with `/done`, and leaves the spike with `/spike-build` or `/spike-draft`.

## The Problem

Ian sends thoughts to a session as they come, often while working in other sessions. He skims replies and skips questions on purpose, because answering them breaks his train of thought. He does answer everything, but in pieces over several messages, sometimes hours apart.

Sessions assume the opposite: that each reply is read in full and answered point by point. Three failures follow.

1.  **Silence read as consent.** An item Ian has not answered yet gets treated as agreed. In the session that produced this design, a partial reply to a report was taken as a finished review.
2.  **Asking instead of investigating.** Sessions stop to ask where to look, or ask permission for read-only checks they could run (a production query, a Slack search, checking upstream before patching). Seen in 7 of 37 status requests (15 cloud sessions and 22 local CLI transcripts in which Ian asked for status, each confirmed by reading the request and the reply).
3.  **Reports Ian can't answer in one pass.** Reports run past 40 lines (7/37), present to-dos as decisions (7/37), re-list stale items (6/37), rest on assumptions Ian has to correct (8/37), and treat Claude's working notes as a report for Ian (this session).

The fix is a mode Ian enters on purpose (not every session works this way), a report shaped by what he can answer by letter, and explicit commands for the points where silence would otherwise be read as a decision.

## Goals

*   No item closes without Ian's answer or a logged Claude decision. A partial reply means the review is still open.
*   Before asking, Claude checks what it can reach without side effects, stopping when a source settles the item. It reports a risk or guess unchecked only with the reason it cannot be checked.
*   Every spike turn ends with a standing list of what Claude is blocked on: decisions Ian owes, ambiguities, investigations Claude cannot run and why, and work in flight.
*   Every decision is surfaced, with its owner set by a fixed rule: Claude decides clear, cheap-to-reverse choices and logs them; clear one-way choices get a recommendation for Ian to confirm; close options go to Ian unranked.
*   `/tldr` produces a report Ian can answer item by item, by letter, across several messages.
*   Claude's working memory survives compaction and lives outside the repo, in a Claude Doc Ian never has to read.
*   A spike ends only through `/spike-build` (implementation) or `/spike-draft` (EGM design doc).

## Non-Goals

*   **Enforcement by hook.** A Stop hook that rejects a turn without the open-items block is deferred until a spike turn ends without the block twice in real use; it would be noisy outside spikes.
*   **`skill-eval` measurement.** Ian evaluates through real use and feedback.
*   **Changing EGM.** `spike-draft` adapts to EGM 0.2.0 as installed.
*   **Making every session a spike.** The default session keeps its normal behaviour apart from the global CLAUDE.md rules.

## Acceptance Criteria

Criteria 1 to 3 are checkable by reading the skill files and CLAUDE.md; criterion 4 by review of this document:

1.  `tldr` lists every item Claude is blocked on and every unanswered item, and no rule lets an item drop without Ian's answer or a logged Claude decision.
2.  Every decision in Who decides and Alternatives Considered is applied to a skill or CLAUDE.md line, or listed as left out.
3.  Every skill rule traces to a failure in The Problem or an Ian decision.
4.  A fresh reviewer can explain the workflow from this document alone.

## Technical Plan

The design is four skills under `claude/skills/` and edits to the global `claude/CLAUDE.md`. Cloud sessions load both from `main` through `cloud-setup.sh`; local sessions load them from the dotfiles checkout.

```mermaid
flowchart LR
    S["/spike"] --> L{"each Ian message"}
    L --> I["record in memory doc,\ninvestigate, update doc"]
    I --> O["reply: change log +\nopen-items block"]
    O --> L
    L -->|"/tldr"| T["tldr report,\nanswered by letter"]
    T -->|"/done"| D["post-review review:\nskipped, still blocked,\nmisunderstandings"]
    D --> L
    L -->|"/spike-build"| B["plan, build, PR"]
    L -->|"/spike-draft"| E["brief in scratchpad,\negm-draft"]
```

### Components

| Component | Trigger | Responsibility | Done when |
|---|---|---|---|
| `spike` | `/spike`, "dump", "just collect for now" | Investigation mode: seven turn rules, memory doc, open-items block, `/done`, sealed proposals | Every turn ends with the block; no item closed without Ian or a logged decision |
| `tldr` | `/tldr`, "where are we", "I've lost track" | Third-person report: verdict, acceptance criteria, decisions owed, decided by session, assumptions, least confident, pre-mortem, what you might be missing | Every open item appears once; nothing Ian closed is re-listed |
| `spike-build` | `/spike-build` | Readiness check, plan from the memory doc, build, PR body from the doc | Acceptance criteria verified against the build |
| `spike-draft` | `/spike-draft` | Readiness check, brief in the scratchpad, locate EGM, run egm-draft in-thread | egm-draft running on the brief |
| `CLAUDE.md` | Every session | Global rules that hold outside spikes: don't assume Ian read everything, check risks before reporting, several fixes per error | Rules apply in non-spike sessions |

### Who decides

Every decision is surfaced; the rule sets only its owner.

| | One clear option | Close options |
|---|---|---|
| Two-way door | Claude decides and logs it; `/tldr` lists it under "Decided by this session" | Ian weighs, unranked |
| One-way door (schema, public interface, deletion, anything sent, money) | Ian confirms Claude's recommendation | Ian weighs, unranked |

Unranked close options follow EGM's reasoning ([google/elephant-goldfish-model#157](https://github.com/google/elephant-goldfish-model/pull/157)): the owner carries the decision's consequences, so Claude does not tilt it. When Claude is unsure whether a door is one-way, it treats it as one-way.

### Working memory

A Claude Doc created on `/spike`, with sections Goal and acceptance criteria, Decisions, Open items, Findings, Alternatives weighed, and Failures observed. Claude reads it after compaction and before `/tldr`, `/spike-build`, and `/spike-draft`. It is never sent to Ian. Not a repo file: `dotfiles` is public and repos hold final state only.

### Open-items block

Ends every spike turn, with empty lines omitted:

```markdown
**Open**
- Needs you: <decisions Ian owes: clear one-way doors, and close options of either kind>
- Ambiguous: <items with the readings considered>
- Blocked: <what Claude cannot investigate, and why>
- Running: <background work>
```

### Sealed proposals

For a contentious one-way door: a fresh subagent, given only the memory doc, writes Claude's proposal to a scratch file, and Claude posts its `sha256sum`. Ian writes his own without seeing Claude's. The comparison yields agreements (settled), differences (close-option decisions for `/tldr`), and blind spots. The hash proves Claude's proposal was fixed before Ian's arrived, which counters anchoring in both directions.

### Labels

Labels follow the global CLAUDE.md sequence, wrapping at the end, but skip any label still on an open item. A carried item is restated in full, because a reused label led Claude to act on the wrong item.

### Exits

Only `/spike-build` and `/spike-draft` end a spike. `spike-draft` reads `installPath` for `egm@egm` from `~/.claude/plugins/installed_plugins.json` and follows `docs/claude.md` and `skills/egm-draft/SKILL.md` directly, because EGM's skills refuse the Skill tool. If either file is missing, it stops and gives Ian EGM's install commands. EGM's rules, including one question per gate, govern from that point.

## Alternatives Considered

| Alternative | Rejected by | Reason |
|---|---|---|
| `/plan` as the mode name | Claude | Collides with Claude Code's built-in `/plan`, which is read-only and ends in an approval prompt |
| `/dump` as the mode name | Ian | `/spike` names Claude's half of the work, investigation |
| Built-in plan mode for investigation | Claude | Read-only blocks writing the memory doc; its approval prompt is the one-shot pattern this design replaces |
| Memory file in the repo or a PR | Ian | Repos hold final state only, and `dotfiles` is public |
| Memory doc as a report for Ian | Ian | It is Claude's notes; Ian reviews only what needs him, in chat |
| Always recommend, or recommend by door type | Ian | A recommendation on close options anchors the owner; recommend only when one option is clearly ahead |
| Adapting `egm-brainstorm` as the spike | Ian | Too different: it interviews synchronously, one question per turn, and drives toward a brief rather than investigating while Ian dumps |
| EGM's one question per turn during the spike | Claude | A harness workaround ([google/elephant-goldfish-model#477](https://github.com/google/elephant-goldfish-model/issues/477)) built for a synchronous interviewer; Ian answers asynchronously |
| Claude proposes the first design (Rensin) | Ian | Anchors Ian on Claude's framing; replaced by sealed proposals |
| One exit command that picks build or draft | Ian | Ian chooses the exit explicitly |
| "go" as the exit word | Ian | Too vague to mark a mode change |
| Removing Background, Requested Feedback, and Output from CLAUDE.md | Ian | claude.ai preferences do not reach local sessions |
| `skill-eval` before merging | Ian | Not useful in his experience; real use is the measure |
| Stop hook enforcing the open-items block | Claude | Deferred: noisy outside spikes, and the skills alone are untested |

## Detailed Implementation

`claude/install` symlinks `~/.claude` to `claude/` for local sessions, and `claude/cloud-setup.sh` copies `claude/` into `~/.claude` for cloud sessions, so new skill directories load in both.

| File | Change | Why |
|---|---|---|
| `claude/skills/spike/SKILL.md` (new) | Description triggers on `/spike`, "dump", "just collect for now", and `/done`. Body: seven turn rules (no external actions or code; silence is not consent, and `/done` ends a review pass without closing items; investigate before asking, including every named risk; who-decides table; every problem gets a fix; no prompting questions; labels never collide), the six-step workflow, sealed proposals, and the open-items block format | Carries every spike-only rule, so normal sessions are unaffected |
| `claude/skills/tldr/SKILL.md` (new) | Description triggers on `/tldr` and "where are we" phrasings. Body: refresh, inventory, drop, write, check steps; the report shape; done-when | Usable inside or outside a spike, so it is its own skill |
| `claude/skills/spike-build/SKILL.md` (new) | Readiness check against the memory doc, plan, build, PR body from the doc, verify acceptance criteria | Explicit exit into implementation |
| `claude/skills/spike-draft/SKILL.md` (new) | Readiness check, brief to `<scratchpad>/concepts_brief.md` in EGM's format, locate EGM via `installed_plugins.json`, follow egm-draft in-thread | Explicit exit into a design doc; EGM's skills refuse the Skill tool |
| `claude/CLAUDE.md` (edit) | Replace "Include only details that change what I'd do next" with "Don't assume I've read everything you wrote"; check risks and guesses before reporting them; errors give several fixes when several exist, with a recommendation; remove "One topic per reply"; scope the Claude Docs line to feedback docs and exclude Claude's working memory; Cursor AI becomes Claude Code; after creating a PR, subscribe to activity only when asked | Rules that must hold in every session, not just spikes |
| `git/ignore` (edit) | Add `concepts_brief.md` and `design_draft.md` | EGM writes its drafting scratch at the repo root; it must never be committed |
| `claude/cloud-setup.sh` (edit) | Copy `git/ignore` to `~/.config/git/ignore` and set `core.excludesfile` | Only `git/install` installs the global ignore, and cloud sessions do not run it |

### Memory doc storage

The memory doc is a Claude Doc titled `Spike: <topic>`. Claude Docs are artifacts, so a later session finds it with the artifacts `list_artifacts` tool, querying `Spike:` by title; Ian does not need to keep the link.

When the Claude Docs connector is unavailable, Claude uses the first available of:

1.  A private artifact with the same title and sections, published with the artifacts tools; findable the same way.
2.  A markdown file on a `spike/<topic>` branch of the private repo the spike is about. Never a public repo such as `dotfiles`, and never merged.
3.  `<scratchpad>/spike-memory.md`, with "Blocked: memory doc is in the scratchpad and is lost when the container is reclaimed" in every open-items block until the spike ends.

Order: durability, then privacy. Several `Spike:` matches go under Ambiguous; Claude picks none.

### Verification

Each acceptance criterion is checked as follows:

1.  `tldr` steps 3 and 5 and `spike` rule 2 contain no step or rule that drops an item without Ian's answer or a logged decision.
2.  Each Who decides rule appears in a skill or CLAUDE.md line; each rejected alternative in Alternatives Considered has no implementation in the skills.
3.  Each rule in the four skills maps to a failure in The Problem or an Ian decision.
4.  `/egm:egm-review` on this document; the comprehension reviewer's summary matches the workflow diagram.

## Open Questions

*   **Does silence-as-consent happen outside this session?** Transcript review found no instance, but coverage was limited (messages truncated to 300 characters; about 60% of cloud sessions unreadable). If real use shows none, `spike` rule 2 may be stricter than needed.
