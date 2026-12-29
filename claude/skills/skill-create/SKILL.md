---
name: skill-create
description: Write a new Claude Code skill (SKILL.md plus bundled files) from a documented gap. Use when the user wants to create, write, draft, or scaffold a skill, turn a workflow from this conversation into a skill, or capture repeated instructions as a reusable skill. Also use for a rewrite that changes what a skill does. Also use to judge or fix an existing skill against the checklist.
---

# skill-create

A skill earns its place by holding something the model cannot derive and firing when it should. Most bad skills fail one of those before a line of the body is written, so this workflow front-loads the checks and writes the body last. The rubric is `references/checklist.md`; read it once now. The evidence behind it is `~/.claude/research/skills.md`.

## Step 1: Prove the gap

Run the headline task with no skill, in a fresh subagent, exactly as the user would ask it. Write down the specific failures: wrong tool, missed convention, wrong format, skipped step. Save them to `<workspace>/gap.md`.

No failures means no skill. Say so and stop. The user may still want the workflow recorded, and the right home is then `CLAUDE.md` or a doc, not a skill.

## Step 2: Choose the home

| The knowledge is needed | Home |
|---|---|
| On every task in the repo | `CLAUDE.md` / `AGENTS.md` |
| Every time an event happens, no judgment | hook (`update-config`) |
| On a nameable request or recurring routine | skill (continue) |

Check the installed roster for an overlapping skill. If one exists, extend it or replace it; never add a sibling that shares its triggers.

## Step 3: Write the description first

Third person. What it does, then when to use it, in the words the user will actually type: the slash name, file types, tool names, the recurring event, casual synonyms. Add one clause naming the nearest thing it should not fire for. Budget is 1,024 characters; spend most of it on triggers.

## Step 4: Write the body

Target about 1,000 tokens. Every line should change a decision the no-skill run got wrong in Step 1; if a line does not map to a failure in `gap.md`, cut it. Then:

- One default path with an escape hatch, never a menu.
- Numbered steps; exact commands where the sequence is fragile, direction where it is not.
- A "done when" line: the verifiable end state.
- A validator to loop against where output quality matters (script, or a checklist file the skill reads).
- Reference material in files linked one level deep from `SKILL.md`, each over 100 lines opened with a table of contents. Mark each file *run* or *read*.
- Fully qualified MCP tool names.

When the skill drives an API or tool you haven't used before, find a cheap way to see what each call really does before the skill relies on it: a scratch folder of fake files, a test user, a dry-run flag. What surprised you is what the skill needs to say. Check the effects the response doesn't show, such as who can still open an item afterwards.

Install it where it will live (`~/.claude/skills/<name>/` via dotfiles, or the repo's `.claude/skills/`).

Done when: the description names triggers in the user's words plus one near-miss, every body line maps to a failure in `gap.md`, the skill passes `references/checklist.md` sections A to D, and it is installed in its home.
