---
name: go
description: Lifts the hold on action and builds what the session decided: code, config, PRs, and messages. Use when the user invokes /go. Inside a spike it also ends the spike, building from the memory doc. Not for a design that needs an EGM design doc first (use spike-draft), nor for starting a spike (use spike).
---

# go: from discussion to building

Until `/go`, the session holds every action with side effects (CLAUDE.md, "Hold until `/go`"). `/go` lifts the hold for the work decided so far. The user's typed `/go` opens the gate (`~/.claude/hooks/hold.py`); loading this skill does not. If the user did not type `/go`, stop.

1. **Find the items.** If a session memory doc exists, re-read it; its open-items checklist is the source. Otherwise use the latest Open block. An item is identified by its label and a short title.
2. **Check readiness.** An item is closed when the user answered it or Claude logged it as a two-way decision, and out when the user said so. Unconfirmed acceptance criteria count as open. If anything is open, run `~/.claude/hooks/hold.py close`, reply with an Open block listing those items, and stop: `/go` builds nothing until every item is decided in or out.
3. **End the spike**, if one is running: spike rules stop here, and the repo's own rules (CLAUDE.md, branch and PR conventions) govern.
4. **Record**, only if a memory doc exists: write the goal and framing to it.
5. **Plan.** State in one short message what will change (files, repos, external actions) and which acceptance criteria each change serves. Proceed without waiting unless a change is a one-way door the user has not confirmed.
6. **Build.** Build from the plan, never from probe output or other work done before `/go`. New work starts on a new branch from the default branch; work on an existing PR stays on its branch. Apply every decision to every file it affects.
7. **Review.** When no human reviews before deploy, when the session wrote its own tests or fakes, or when the change touches PII, money, or deletion, spawn an Opus review subagent on the diff. Tests written in the session share its assumptions, so only a reader without the session's reasoning catches what both got wrong. Give it:
    - the changed files;
    - the source of any library the code depends on, so it checks behaviour instead of recalling it;
    - a focus list of the paths most likely to be wrong.

    Leave out the session's reasoning for why the code is right. Ask for real defects only, each with file:line, a concrete failure scenario, and a one-line fix, plus what it checked and found fine. Fix the findings, re-run the tests, and list any finding left unfixed, with the reason, in the PR body.

8. **PR body**: the goal, the decisions with who made them and why, the alternatives weighed, and what was left out.
9. **Verify against the acceptance criteria**, and report each as met, not met, or not testable yet.

The gate stays open for feedback on this work, in chat or on the PR. When the user starts a new topic, run `~/.claude/hooks/hold.py close` before acting on it; the new topic needs its own `/go`.

Done when: every decision is applied or listed as left out, the review ran or none of its conditions held, each acceptance criterion has a verdict, and the done report says the gate is open for feedback on this work only.
