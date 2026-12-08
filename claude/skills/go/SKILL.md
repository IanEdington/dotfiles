---
name: go
description: Lifts the hold on action and builds what the session decided: code, config, PRs, and messages. Use when the user invokes /go. Inside a spike it also ends the spike, building from the memory doc. Not for a design that needs an EGM design doc first (use spike-draft), nor for starting a spike (use spike).
---

# go: from discussion to building

Until `/go`, the session holds every action with side effects (CLAUDE.md, "Hold until `/go`"). `/go` lifts the hold for the work decided so far.

1. **Find the items.** If a session memory doc exists, re-read it; its open-items checklist is the source. Otherwise use the latest Open block. An item is identified by its label and a short title.
2. **Check readiness.** An item is closed when the user answered it or Claude logged it as a two-way decision, and out when the user said so. Unconfirmed acceptance criteria count as open. If anything is open, reply with an Open block listing those items and stop: `/go` builds nothing until every item is decided in or out.
3. **End the spike**, if one is running: spike rules stop here, and the repo's own rules (CLAUDE.md, branch and PR conventions) govern.
4. **Record**, only if a memory doc exists: write the goal and framing to it.
5. **Plan.** State in one short message what will change (files, repos, external actions) and which acceptance criteria each change serves. Proceed without waiting unless a change is a one-way door the user has not confirmed.
6. **Build.** Apply every decision to every file it affects.
7. **PR body**: the goal, the decisions with who made them and why, the alternatives weighed, and what was left out.
8. **Verify against the acceptance criteria**, and report each as met, not met, or not testable yet.

The hold comes back when the work is reported done. Review comments on that PR stay in scope; anything else needs a new `/go`.

Done when: every decision is applied or listed as left out, each acceptance criterion has a verdict, and the done report says the hold is back.
