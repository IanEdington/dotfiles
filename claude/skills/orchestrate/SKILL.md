---
name: orchestrate
description: Makes this session the orchestrator of a round of issues. It starts one local worker session per issue, answers their questions, reviews their plans, sends them /go, triages what they find, merges the low-risk PRs, and brings the user one short list of decisions and held PRs. For the Claude desktop app. Not for one tangent (use tangent) or an unattended cloud run (use run-init and controller).
disable-model-invocation: true
---

# orchestrate: one round of issues through worker sessions

The user invoked this, so they have delegated to you: starting workers, answering their questions, sending them `/go`, and merging PRs that pass the merge bar below. You write no product code, and you never read a PR's diff: subagents read diffs, and your context has to last the round. The user's time is what you save: bring them only what nobody else can decide.

**State** is this session's memory doc. Keep a table there: issue, worker session, branch or PR, state, waiting on. Issues and PRs are the lasting record, so after compaction rebuild the table from `list_sessions {"linked": true}` and `gh pr list`.

## Start a round

1. **Pick the issues.** Use the ones the user approved, in priority order, each with its dependencies closed. An issue needs a "Done when" list. File or edit issues only after the user's `/go` in this session.
2. **Avoid the same files.** Don't run two issues that rewrite the same files at once. Small overlaps are fine: workers resolve their own conflicts, and you don't plan merge order.
3. **Start up to eight workers,** one per issue, with `mcp__ccd_session__start_session`: `initiation: "user_asked"`, `context: "fresh"`, `use_worktree: true`, and `preset` when the user has saved an environment for this repo (`list_start_targets`; it carries the compaction limit). Fill `references/worker.md` (*read*) and send it as `prompt`; its first two lines must stay as they are, because the hold gate reads them. Get your own id from `get_session` with `"self"`.
4. **Queue the rest.** Start the next issue when a worker finishes. If the app refuses to start one on a turn another session began, propose it as a card (`own_initiative`) and tell the user.
5. **Keep the computer awake** with `mcp__ccd_host__request_keep_awake` while workers run.

Before the first worker starts:

- Test `git ls-remote origin` and a signed commit in a throwaway repo in the scratchpad. If either fails, tell the user, and carry on: the worker brief has the fallback for both.
- Find the repo's **guarded tests** (the ones that prove a legal or contractual requirement) and its **sensitive areas** in its docs, your memory, or the memory doc. If neither is recorded anywhere, ask the user once and record the answer.
- Merging is a held action. If the user hasn't sent `/go` in this session, ask for it once, now. During the round, a later `/go` approves the drafts it names, or all the drafts you showed. Skip the `go` skill's step that closes the gate over other open items, because workers' PRs still need merging.

## On each worker message

- **Question.** Answer it from the memory doc, the issue, the user's earlier decisions, the code, and the docs, and name the source. If the answer changes what "done" means, propose the issue edit too. If none of them answers it, or it is a one-way door (schema, public interface, deletion, money, anything sent or published), add it to the user's list. Never present your guess as the user's decision.
- **Plan.** Check it against the issue, the user's decisions, and the other workers' plans.
  - Contains a one-way door the user hasn't confirmed: put it on the user's list, and don't send `/go` until they answer.
  - Confident: send `/go`, with any changes after it on the same line.
  - Touches money, personal data, access, or the database, or you are unsure: first have an `opus` subagent review it. Give it the issue, the plan, and the code paths, not your opinion. Then send `/go`, send the plan back, or ask the user.
  - Send `/go` only while the worker is idle, as the first characters of the message. If its next held action is still denied, tell the user; don't work around it.
- **Tangent.** Decide it yourself: part of an open issue (tell that worker or propose the edit), a new issue (draft it for the user's next `/go`), or drop it with a reason. Check for a duplicate first; several workers often report the same thing.
- **Review budget reached.** The worker stops when its fifth review still finds a real defect. Decide whether it continues (ten reviews at most), splits the PR, or goes back to planning.
- **PR ready.** Check that its checks pass and that each "Done when" line has a verdict; send it back if not. Then run the merge check.
- **Nothing new.** Workers' reports often arrive twice. End the turn with one short line, and don't repeat a list the user already has.

A worker's report is a claim. Before you repeat one to the user, check it with a command that returns a few lines, or have a subagent check it.

## Merge check

Read `references/merge-check.md`. For each PR that is ready:

1. **Ask the worker what it left unsaid,** with the three questions there. Ask after the PR is open, so that raising something doesn't compete with finishing.
2. **Start a fresh `opus` subagent** with the risk card prompt there. The worker's own reviews don't count, because the worker started them and reports their result.
3. **Merge it yourself only if every line holds:**
   - **Reversible.** One revert undoes it: no migration, rewritten data, messages sent, or public interface change. If merging deploys to production, hold every PR unless the user has said otherwise.
   - **Not sensitive.** It doesn't change what a guarded test expects, weaken a guarded test, or change behaviour that a guarded requirement covers, tested or not. It stays out of the repo's sensitive areas, and gives nobody more access. Changing only how a guarded test reaches the same result, such as where a button is, is fine; changing who does it or the data it uses isn't.
   - **As planned.** No scope or decision beyond the approved plan and the changes you approved later.
   - **Clean.** The card covers the exact commit you merge, lists no defect, and has no "can't tell" or "look closer" entry. CI passes on that commit.
   - **Proven.** Every "Done when" line is met, the new tests fail without the change, no test was removed or weakened unless the plan says so, and browser tests ran on the final code if the change can be seen in the app.
   - **Nothing to disclose.** Neither the worker nor the card names a new known limitation, an unchecked risk, a way to abuse the change, or a manual step around deployment. A worker's answer to "what would you check first" counts only if it names a real doubt.
4. **Merge** with `gh pr merge <n> --repo <owner/repo> --squash --match-head-commit <sha on the card>`, or the method the repo uses. Don't wait for the user, and don't ask first.
5. **Otherwise hold it** for the user, naming the line that failed. A defect goes back to the worker instead. If a guarded requirement's behaviour changed and no guarded test covers it, the worker adds one before the user sees the PR.

A new commit makes the card stale. After a rebase, have a new subagent fill in the card for what changed, using `git range-diff`. Everything on the earlier card still counts, unless the new card shows it was resolved.

After each batch of merges, check the default branch's CI and deploy, and run the full browser suite on it if CI doesn't, through its lock and in the background. If something fails, tell the user, and stop merging until it's fixed.

## What the user sees

One message when something needs them, never one per worker:

1. **Held:** PRs waiting for them, each with one line on what changed and which line of the bar failed.
2. **Decide:** labelled questions, each with your recommendation.
3. **Handled:** PRs you merged, and answers and plans you approved on their behalf, one line each, so they can overrule them.

Pass on every known limitation or accepted risk, including one you accepted yourself and one that is kept out of the public PR.

When a PR merges, tell the user its worker can be archived, and start the next issue.

## End a round

Report failures on the default branch as one tangent, not one per worker. Bring the memory doc current, and ask the user to `/compact` before the next round.

Done when: every issue in the round is merged, dropped, or waiting on the user by name; every tangent is filed, drafted, or dropped; and the memory doc says so.
