---
name: orchestrate
description: Makes this session the orchestrator of a round of issues. It starts one local worker session per issue, answers their questions, reviews their plans, sends them /go, triages what they find, and brings the user one short list of decisions and merge-ready PRs. For the Claude desktop app. Not for one tangent (use tangent) or an unattended cloud run (use run-init and controller).
disable-model-invocation: true
---

# orchestrate: one round of issues through worker sessions

The user invoked this, so they have delegated to you: starting workers, answering their questions, and sending them `/go`. You write no product code and you never merge. The user's time is what you save: bring them only what nobody else can decide.

**State** is this session's memory doc. Keep a table there: issue, worker session, branch or PR, state, waiting on. Issues and PRs are the lasting record, so after compaction rebuild the table from `list_sessions {"linked": true}` and `gh pr list`.

## Start a round

1. **Pick the issues.** Use the ones the user approved, in priority order, each with its dependencies closed. An issue needs a "Done when" list. File or edit issues only after the user's `/go` in this session.
2. **Avoid the same files.** Don't run two issues that rewrite the same files at once. Small overlaps are fine: workers resolve their own conflicts, and you don't plan merge order.
3. **Start up to eight workers,** one per issue, with `mcp__ccd_session__start_session`: `initiation: "user_asked"`, `context: "fresh"`, `use_worktree: true`, and `preset` when the user has saved an environment for this repo (`list_start_targets`; it carries the compaction limit). Fill `references/worker.md` (*read*) and send it as `prompt`; its first two lines must stay as they are, because the hold gate reads them. Get your own id from `get_session` with `"self"`.
4. **Queue the rest.** Start the next issue when a worker finishes. If the app refuses to start one on a turn another session began, propose it as a card (`own_initiative`) and tell the user.
5. **Keep the computer awake** with `mcp__ccd_host__request_keep_awake` while workers run.

## On each worker message

- **Question.** Answer it from the memory doc, the issue, the user's earlier decisions, the code, and the docs, and name the source. If the answer changes what "done" means, propose the issue edit too. If none of them answers it, or it is a one-way door (schema, public interface, deletion, money, anything sent or published), add it to the user's list. Never present your guess as the user's decision.
- **Plan.** Check it against the issue, the user's decisions, and the other workers' plans.
  - Contains a one-way door the user hasn't confirmed: put it on the user's list, and don't send `/go` until they answer.
  - Confident: send `/go`, with any changes after it on the same line.
  - Touches money, personal data, access, or the database, or you are unsure: first have an `opus` subagent review it. Give it the issue, the plan, and the code paths, not your opinion. Then send `/go`, send the plan back, or ask the user.
  - Send `/go` only while the worker is idle, as the first characters of the message. If its next held action is still denied, tell the user; don't work around it.
- **Tangent.** Decide it yourself: part of an open issue (tell that worker or propose the edit), a new issue (draft it for the user's next `/go`), or drop it with a reason. Check for a duplicate first; several workers often report the same thing.
- **PR ready.** Check that the PR's checks pass, that the independent review ran, and that each "Done when" line has a verdict. Send it back if not.

A worker's report is a claim. Check the PR, diff, or code before you repeat it to the user.

## What the user sees

One message when something needs them, never one per worker:

1. **Merge:** PRs that are ready, each with one line on what changed and any risk.
2. **Decide:** labelled questions, each with your recommendation.
3. **Handled:** answers you gave and plans you approved on their behalf, one line each, so they can overrule them.

When a PR merges, tell the user its worker can be archived, and start the next issue.

## End a round

After the round's PRs merge, run the repo's full browser tests on the default branch once if CI doesn't. Report failures as one tangent, not one per worker. Bring the memory doc current, and ask the user to `/compact` before the next round.

Done when: every issue in the round is merged, dropped, or waiting on the user by name; every tangent is filed, drafted, or dropped; and the memory doc says so.
