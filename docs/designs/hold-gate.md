# Hold gate until /go

*   **Author:** Ian Edington
*   **Status:** Implemented
*   **Date:** 2026-12-22

## Overview

A hook, `claude/hooks/hold.py`, denies side-effecting tool calls in interactive Claude Code sessions until the user types `/go`. When a call is denied, Claude either lists it as ready for `/go` or tells the user it belongs in pre-`/go` research, and the user decides whether to add it to the allowlist. The gate starts strict and is loosened by use.

## The Problem

A prose rule alone does not hold. On 2026-12-21, before any `/go`, a session read the user's answer to its own question as authorization, rebased three branches, and amended a commit. An agent that believes it is authorized reads every rule as satisfied, so the check has to sit outside the agent's reading.

## Goals

*   Before `/go`, no push, no `gh` write, no change to a named branch, no file edit outside scratch paths and `docs/designs/`, and no MCP call that is neither a recognized read nor on the allowlist.
*   Exploration continues: reads, scratch files, design drafts, and trial rebases in detached scratch worktrees pass.
*   Every wrong denial reaches the user with a proposed allowlist entry.
*   Run, tangent, and scheduled sessions are never gated.
*   No work done before `/go` is reused in the build.

## Non-Goals

*   Stopping deliberate workarounds. The gate prevents mistakes.
*   Catching file writes made through shell commands, or `curl` writes.
*   Protecting uncommitted work. `git restore`, `git clean`, `git checkout -- <path>`, and `git stash` pass; other hooks and permission rules still apply to them.

## Critical User Journeys (CUJs)

| CUJ | Given | When | Then |
|---|---|---|---|
| 1. An answer is not a go | Gate closed | User answers "can you do the rebase and then merge all three?"; Claude runs `git rebase` on a branch | Denied; Claude replies "ready for `/go`" |
| 2. A probe | Gate closed | Claude rebases in a detached worktree under scratch | Allowed; the conflict is reported, not resolved |
| 3. A wrong denial | Gate closed | A read-only MCP tool is denied | Claude names the tool and why research needs it, labelled for a one-character answer |
| 4. `/go` with open items | Items open | User types `/go` | The gate opens; the `/go` skill runs `hold.py close`, lists the items, and stops |
| 5. Feedback in chat | Gate open after a build | User gives PR feedback in chat | Still open; it closes on `/hold` or when Claude closes it at a new topic |
| 6. A scheduled session | A scheduled task started the session | The session commits and opens a PR | Allowed |
| 7. An orchestrated worker | The worker's brief names its orchestrator | A message from that session starts with `/go` | The worker's gate opens; the same message from any other session does nothing |
| 8. A run session | First prompt has a role mark | The session or its subagent pushes | Allowed |

## Technical Plan (Architecture)

```mermaid
stateDiagram-v2
  [*] --> closed
  closed --> open: user types /go
  closed --> open: a worker's orchestrator sends /go
  open --> closed: user types /hold
  open --> closed: Claude runs hold.py close
```

**State.** The file `~/.claude/session-env/<session_id>/hold`. Present means open.

**Prompt hook.** `hold.py prompt` on UserPromptSubmit: a prompt that starts with `/go` creates the file; one that starts with `/hold` deletes it. The harness loads a skill from a slash command only at the start of a prompt, so the gate never opens without the `/go` skill's steps. Anywhere else, `/go` does nothing, and the next held action is denied.

**Orchestrated workers.** `/orchestrate` starts worker sessions, and the user delegates `/go` to the orchestrator. A message from another session opens the gate only when the worker's first prompt starts with `You are an orchestrated worker`, a line of it reads `Orchestrator: <session id>`, the message's `from` is that id, and its text starts with `/go`. The app writes `from`. `/hold` closes the gate the same way. The `/go` skill does not load from a message, so the worker's brief carries the build steps. A message that reaches a worker in the middle of a turn may not run the prompt hook, so the orchestrator sends `/go` when the worker is idle.

**Skill loading.** The `go` skill carries `disable-model-invocation`, so Claude cannot load it. The `hold` skill does not: loading it closes the gate, which is safe.

**Close.** `hold.py close` deletes the file, using `CLAUDE_CODE_SESSION_ID`. It exits non-zero if the variable is unset.

**Gate.** `hold.py check` on PreToolUse:

1.  State file present: allow.
2.  The transcript's first prompt starts with a run role mark or `You are a tangent session`, after any `<system-reminder>` blocks and `Background (from the session that started this one)` section the app puts first: allow. A subagent's payload carries its parent's `session_id` and `transcript_path`, so steps 1 and 2 cover subagents.
3.  `CLAUDE_CODE_ENTRYPOINT` is `remote_trigger`, which means a scheduled task started the session: allow.
4.  Classify. Held: deny.

**What is held.**

| Tool | Held |
|---|---|
| Edit, Write, MultiEdit, NotebookEdit | Realpath outside the payload's `scratchpad_dir` when present, `/tmp`, `$TMPDIR` when set, and `~/.claude/projects/*/memory` |
| Bash `git` | `push`; `commit`, `rebase`, `merge`, `cherry-pick`, `revert`, `reset`, `am`, and `pull` when the target work tree's HEAD is on a branch, or a rebase of a branch is in progress there; `rebase` with a branch argument; `branch` with a delete, force, or move flag; `checkout -B`, `switch -C`, and `worktree add -B`; `tag` with a name; `update-ref` |
| Bash `gh` | `gh api` with a method other than GET, or with `-f`, `-F`, `--field`, `--raw-field`, or `--input` and no method; any other subcommand whose verb is not `view`, `list`, `status`, `diff`, `checks`, or `search` |
| Bash `tofu`, `terraform`, and `tfwithsecrets.sh` | `apply`, `destroy`, `import`, `refresh`, `taint`, `untaint`, `force-unlock`, and `test`; `state` with `mv`, `rm`, `push`, or `replace-provider`, or their aliases; `workspace` with `new`, `delete`, or `select -or-create`; `init` with `-migrate-state` or `-force-copy` |
| MCP | Every tool that is not a recognized read |

The allowlist overrides every row.

The target work tree comes from the payload's `cwd`, `cd`, `git -C`, `env -C`, `sudo -D`, and `mise -C`, followed through the command line, variables included. A `checkout` or `switch` earlier on the line counts as landing on a branch unless it detaches HEAD. A small lexer respects quotes, drops comments, redirects, and heredoc bodies, and searches `$(...)`, backticks, `bash -c`, `eval`, `find -exec`, `xargs`, and `mise exec`. Except for `push`, git commands in a throwaway repo, whose `.git` is itself in scratch, pass. `gh api graphql` queries pass and mutations are held.

**MCP reads.** Split the tool name into words. The first word that is a known read or write verb decides: `wp_get_post` is a read, `add_task_to_list` is a write. No known verb means held. A name that mixes a read and a write, such as `get_or_create_user`, passes.

**Allowlist.** `claude/hooks/hold_allow.txt` holds one glob per line. A line matches the action named in the denial, whatever the tool: `mcp__playwright__browser_navigate`, `gh run watch`, or `Edit */docs/designs/*`. The last one lets `/spike-draft` write a design before `/go`; committing it is still held. The list itself is editable before `/go`, so a line the user approves works right away; in a cloud session it lasts only as long as the container unless it reaches `main`.

**Deny message.** It names the action and tells Claude to list it as ready for `/go`, or to tell the user which open question it answers and propose the `hold_allow.txt` line, and not to reach it another way.

**Durable record.** The gate writes no log file. A denial is a tool result in the session transcript, and Claude surfaces the wrong ones in chat, so nothing depends on the container's disk.

**Failure.** The command registered in `claude/settings.json` exits 2 when `hold.py` fails, which blocks the call, so a crash, a syntax error, or a missing file fails closed. Creating `~/.claude/state/hold-off` disables the gate. A call that names that file passes even when `hold.py` crashes, so the user can ask for it in chat when there is no terminal. A hook timeout does not block; accepted.

## Alternatives Considered

| Alternative | Why not |
|---|---|
| Reword the prose rule | Rejected by author: the rule already named this case and failed |
| Three states, with the `/go` skill opening the gate after readiness | Rejected by author: more parts, and the review found two ways it breaks |
| Hold MCP tools by write-verb name | Rejected by author: a missed name is silent, a wrong denial is visible and cheap to open |
| Log-only first phase | Rejected by author: nothing surfaces to the user, and cloud logs are lost with the container |
| Read the transcript instead of a state file | Rejected by Claude: its advantage is tamper resistance, which is out of scope |
| Exempt orchestrated workers from the gate, as run sessions are | Rejected by Claude: a worker could then build before anyone approved its plan |
| Built-in plan mode | Rejected by author: not part of how the author works |

## Known Limits

*   Of the shell commands, only `git`, `gh`, `tofu`, and `terraform` are checked. Of the scripts that wrap them, only `tfwithsecrets.sh` is. `ssh`, `kubectl`, `docker push`, and other commands that change remote systems pass, and unlike a wrong denial, nothing surfaces them.
*   Claude closing the gate at a new topic is a judgement call. A missed close leaves the gate open; `/hold` closes it.
*   A scheduled session stays exempt after the user joins it. An unattended session started another way, such as `claude -p`, stays held unless its prompt starts with `/go`.
*   The harness facts this relies on (raw `prompt` text, subagents sharing `session_id` and `transcript_path`) are recorded in `claude/skills/cloud-environments/references/gotchas.md`.

*Drafted with EGM*
