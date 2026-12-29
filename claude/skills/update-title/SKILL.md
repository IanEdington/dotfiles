---
name: update-title
description: Rename the current Claude Code session with a short, specific title derived from the conversation. Use when the user invokes /update-title, or asks to rename, retitle, or name this chat or session, or when the auto-derived name (e.g. "dotfiles-63") no longer reflects what the session became.
---

# update-title

The title is how the user finds this session in a list of thirty later. Replace
the stale auto-name ("dotfiles-63") with one that names what the session became.
Choose the title well (the whole value), then apply it.

## Step 1: Choose the title

Format: `<project>: <subject>`, plus ` [owner/repo#123]` when the session
works on a specific issue or PR, e.g.
`dotfiles: session naming hook [ianedington/dotfiles#42]`. The prefix groups
sessions by the larger effort; the suffix is for grepping and lookup.

**Project.** The larger effort, not necessarily the repo. Take it from the
session itself (CLAUDE.md, the ticket, what the user said); otherwise use the
repo name without the owner; otherwise one topic word. Lowercase, one or two
words. No list of projects is kept anywhere, because these dotfiles are public.

**Subject.** Write it like a good commit or PR title: a short, specific noun
phrase summarizing the whole body of work. Title the session's through-line,
not just the first message, and draft a few to keep the most specific.

1. **Name the subject, not the activity.** "Fix parser unicode crash", not
   "Debugging". A verb is fine if a concrete noun follows.
2. **Front-load the distinctive word**: sidebars truncate from the right.
3. **Short noun phrase, ~2 to 6 words.** Sentence case, no trailing period.
4. **Distinctive in the list.** Drop words every session shares: "session",
   "work", "help".
5. **No appended explainer** after a dash; keep the half that names it.

Skip the `fix:`/`feat:` prefix and the imperative mood: a session is often a
topic or a question, not a merged change ("airflow: DAG retry backoff", not
"fix: add DAG retry backoff").

For a thin session (a quick question), `<project>: <two-word topic>` is correct.

## Step 2: Apply it

```
ToolSearch("select:mcp__ccd_session_mgmt__set_session_title,mcp__Claude_Code_Remote__get_session,mcp__Claude_Code_Remote__set_session_title")
```

Use the first that loads:

1. **`mcp__ccd_session_mgmt__set_session_title`**: pass `session_id: "self"`.
2. **`mcp__Claude_Code_Remote__set_session_title`**: pass the id from
   `get_session` called with no arguments.
3. **Neither**: give the user `/rename <title>` to paste.

Report the title and one or two alternates.
