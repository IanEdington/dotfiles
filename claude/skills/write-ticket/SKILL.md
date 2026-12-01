---
name: write-ticket
description: Writes or rewrites tickets (GitHub issues, ClickUp tasks, Jira stories) so a volunteer who did not write them can start without a meeting, and splits long design issues into pickup-sized tickets. Use when asked to write, draft, file, expand, split, or rewrite a ticket, issue, task, story, bug report, or "good first issue", to turn a Slack ask or a title-only ClickUp task into a ticket, or to check whether backlog issues are ready for someone else. Carries the Green Party of Ontario tech team's conventions (gpo/* repos, Qomon, CiviCRM, Cedar). Not for PR descriptions, commit messages, design docs, or run plans with milestones (use run-plan).
---

# write-ticket

The reader is a core volunteer with a few hours, who did not write the ticket and cannot ask in real time. Every ticket must let them start, finish, and know they finished, alone.

Conventions for the GPO team (repos, people, mission checks) are in `references/gpo.md` (*read* before writing any GPO ticket).

## Steps

1. **Gather before writing.** Read the source in full: the parent issue, the ClickUp task with its list, folder, siblings, and due date, the Slack thread, the code path it names. Use `gh api` for GitHub and `mcp__ClickUp__clickup_get_task` with `include: ["description","subtasks","dependencies"]` for ClickUp. If what the work is still isn't clear, write the questions into the ticket under **Open questions**, addressed to a named person. Never fill gaps with a plausible plan: an invented runbook is worse than a title-only task.
2. **Decide if it is code.** Content edits in the WordPress editor, Qomon or CiviCRM configuration, and account admin are ClickUp tasks with click-path steps, not GitHub issues. Say which and why in one line.
3. **Slice to one sitting.** Each ticket is S (≤2 h) or M (≤1 day). Anything larger is split vertically: each slice ships something observable on staging. Mark dependencies (`Depends on #N`). A design issue stays as the parent; slices link to it rather than copying it.
4. **Write each ticket in the template below.** Keep the body under about 300 words. Link to the long design issue instead of restating it.
5. **Run the mission checks** in `references/gpo.md`. Each that applies becomes an acceptance criterion, not a note.
6. **Validate** against the checklist below; fix and re-check until every line passes.
7. **Show drafts; do not post** until the user says so. On approval, file GitHub issues with `gh api repos/<owner>/<repo>/issues -f title=... -f body=...` and ClickUp tasks with `mcp__ClickUp__clickup_create_task`.

## Template

```markdown
**Why:** <who is affected and what goes wrong for them today, 1-2 sentences>
**Size:** S | M   **Depends on:** <#N or none>   **Ask:** <person, for what>

## Done when
- [ ] <observable on staging, testable by someone else>

## Start here
- <file path / admin URL / repro steps / test command>

## Out of scope
- <adjacent thing a volunteer would reasonably try to do too>

## Open questions
- <@person: question>   (omit section if none)
```

Title: verb + outcome, readable on a board. Bugs replace **Start here** with steps to reproduce, expected, and actual. Spikes replace **Done when** with the question, a time-box, and the output (a comment with a recommendation).

## Example

Input: "Ailsa asked if we can fix white-on-white and white-on-yellow text on the WHH Greens page."

```markdown
Fix unreadable white text on the WHH Greens page
**Why:** Visitors with low vision, and anyone on a bright screen, can't read parts of the page; Shawna Percy's accessibility report flagged it.
**Size:** S   **Depends on:** none   **Ask:** Ailsa Kay, for the report and who last edited the page

## Done when
- [ ] Every text block on the page passes WCAG AA contrast (4.5:1 body, 3:1 large) in axe or the WebAIM checker
- [ ] Before/after screenshots posted on the task

## Start here
- WordPress editor for the WHH Greens page; check block colour settings first. Only if the colour comes from the theme, open a gpo/gpo-ca issue for `web/themes/gpo-web`.

## Out of scope
- Restyling the page or other riding pages
```

(ClickUp task, not a GitHub issue: it is a content edit.)

## Readiness checklist

- [ ] Why names a real person or group and the harm today
- [ ] Size is S or M; dependencies named
- [ ] Every "Done when" line can be checked by someone other than the author
- [ ] Start here has at least one concrete path, URL, or command
- [ ] Out of scope has at least one item
- [ ] Applicable mission checks appear as "Done when" lines
- [ ] Nothing in the ticket was invented; unknowns are Open questions with a name

Done when: each ticket passes the checklist and the user has the drafts (or the filed links, if they approved posting).
