---
name: spike-build
description: Ends a spike and starts building from its memory doc: code, config, PRs, and messages the spike decided on. Use when the user invokes /spike-build, or says the spike is ready to build or implement. Not for a design that needs an EGM design doc first (use spike-draft), nor for starting a spike (use spike).
---

# spike-build: from spike to implementation

1. **Check readiness.** Re-read the memory doc. If decisions the user owes are still open, or acceptance criteria are unconfirmed, list them and stop; the user decides whether to build anyway.
2. **Plan from the doc.** State in one short message what will change (files, repos, external actions) and which acceptance criteria each change serves. Proceed without waiting unless a change is a one-way door the user has not confirmed.
3. **Build.** Apply every decision to every file it affects. Spike rules end here; the repo's own rules (CLAUDE.md, branch and PR conventions) govern.
4. **PR body from the doc**: the goal, decisions with who made them and why, alternatives weighed, and what was left out.
5. **Verify against the acceptance criteria** and report each as met, not met, or not testable yet.

Done when: every decision in the memory doc is applied or listed as left out, and each acceptance criterion has a verdict.
