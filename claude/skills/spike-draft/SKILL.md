---
name: spike-draft
description: Ends a spike's brainstorm and starts the EGM design draft from it in one step. Exports the spike's memory doc to a concepts brief outside the repo, then runs egm-draft on that brief in the same session. Use when the user invokes /spike-draft, or says the spike is ready to draft, "write the design doc", or "switch to EGM". Not for starting a spike (use spike), the status report (use tldr), or reviewing a finished design (the user runs /egm:egm-review).
---

# spike-draft: from spike to EGM draft

This is the fixed switch point from brainstorming to drafting. After it, the session follows EGM's drafting process.

1. **Check readiness.** Re-read the memory doc. If decisions the user owes are still open, or acceptance criteria are unconfirmed, list them and stop; the user decides whether to draft anyway.
2. **Write the brief** to `<scratchpad>/concepts_brief.md`, never inside the repo, in EGM's brief format:
   - `# <Feature>`, then Author (from `git config user.name`) and Date.
   - **Overview**: the goal, plain English.
   - **Analysis**: findings with sources.
   - **Goals vs. Non-Goals**, including the acceptance criteria.
   - **Alternatives Weighed**: every rejected option with its reason and who rejected it.
   - **Key Decisions & Staging for Next Steps**: each decision with who made it.
3. **Find EGM.** Read `~/.claude/plugins/installed_plugins.json` and take `installPath` for `egm@egm`. That is the plugin root; use it wherever EGM's files say `${CLAUDE_PLUGIN_ROOT}`. If EGM is not installed, or `<root>/docs/claude.md` or `<root>/skills/egm-draft/SKILL.md` is missing, give the user the install commands from its README and stop.
4. **Run egm-draft in this session.** EGM's skills refuse the Skill tool, so read `<root>/docs/claude.md`, then `<root>/skills/egm-draft/SKILL.md`, and follow it with the brief's absolute path as its input.
5. From here EGM's rules govern drafting, including its one question at a time. The spike rules no longer apply.

Done when: the brief exists outside the repo, every open spike decision was either resolved or shown to the user before drafting, and egm-draft is running on the brief.
