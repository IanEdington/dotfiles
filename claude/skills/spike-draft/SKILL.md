---
name: spike-draft
description: Ends a spike's brainstorm and starts the EGM design draft from it in one step. Exports the spike's memory doc, including its Problem answers and Goldfish review, to a concepts brief in EGM's template outside the repo, then runs egm-draft on that brief in the same session. Use when the user invokes /spike-draft, or says the spike is ready to draft, "write the design doc", or "switch to EGM". Not for starting a spike (use spike), the status report (use tldr), or reviewing a finished design (the user runs /egm:egm-review).
---

# spike-draft: from spike to EGM draft

This is the fixed switch point from brainstorming to drafting. After it, the session follows EGM's drafting process.

1. **Check readiness.** Re-read the memory doc. It is not ready while any of these holds:
   - a decision the user owes is open, or the acceptance criteria are unconfirmed;
   - a Problem item (problem, today, consumer, constraints, boundaries, success) is unresolved;
   - the Goldfish review is missing or stale, or one of its Blocker or Major objections is unresolved.

   If not ready, list each failing item in full and stop; the user decides whether to draft anyway, and the spike rules still apply. When the review is missing or stale and the Problem items are resolved, start it first (spike's Goldfish review section) so its objections join the list.
2. **Write the brief** to `<scratchpad>/concepts_brief.md`, never inside the repo, filling EGM's template from `skills/egm-brainstorm/SKILL.md` Step 2 in plain English, without promotional adjectives:

   ```markdown
   # <Feature>

   * **Author:** <git config user.name, else GIT_AUTHOR_NAME, else ask>
   * **Date:** <YYYY-MM-DD>

   ## Overview

   <Goal, target user, and value. Then the six Problem answers, one line each.>

   ## Analysis

   <The Goldfish review, deduplicated across lenses: inventive contradictions, suggested catalog patterns, secondary trade-offs, and the Ideal Final Result, each finding naming its lens and, for Blockers and Majors, how the spike resolved it. Name any lens that did not run. Then the spike's own findings with sources.>

   ## Goals vs. Non-Goals

   * **In-Scope Goals:** <including the acceptance criteria and hard constraints>
   * **Out-of-Scope Non-Goals:** <including the Problem boundaries>

   ## Alternatives Weighed

   * <Option>: Rejected by author: <reason>
   * <Option>: Rejected by Claude during the spike: <reason>

   ## Key Decisions & Staging for Next Steps

   * <Decision> (decided by <author | Claude>)
   ```
3. **Check the brief** against the template: headings and Author and Date bullets match exactly, every Blocker and Major objection appears in Analysis with its resolution, every rejected option in the memory doc appears in Alternatives Weighed with who rejected it, and every decision appears with its owner. Fix and recheck until all hold.
4. **Find EGM.** Read `~/.claude/plugins/installed_plugins.json` and take `installPath` for `egm@egm`. That is the plugin root; use it wherever EGM's files say `${CLAUDE_PLUGIN_ROOT}`. If EGM is not installed, or `<root>/docs/claude.md` or `<root>/skills/egm-draft/SKILL.md` is missing, give the user the install commands from its README and stop.
5. **Run egm-draft in this session.** EGM's skills refuse the Skill tool, so read `<root>/docs/claude.md`, then `<root>/skills/egm-draft/SKILL.md`, and follow it with the brief's absolute path as its input and the line `EGM artifact directory: <repo>/docs/designs`. The hold gate allows edits there before `/go`; committing the design waits for `/go`.
6. From here EGM's rules govern drafting, including its one question at a time. The spike rules no longer apply.

Done when: the brief exists outside the repo, matches EGM's template with a lens-based Analysis, every open spike item was either resolved or shown to the user before drafting, and egm-draft is running on the brief.
