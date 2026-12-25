# Merge check

Two messages for each PR that is ready. Fill every `<…>`.

## To the worker

Send it once its PR is open and it has reported.

```markdown
Your PR is in. Before I decide on the merge, answer each of these, with "nothing" where that's true:
1. What did you notice and not fix or mention, in this change or near it?
2. What did you assume or decide that the approved plan didn't say?
3. If this breaks after it merges, what would you check first, and why?
Raising something doesn't undo your work. Leaving it out does harm.
```

## To the subagent

Give it the facts below, and leave out the worker's report, its answers, and your opinion.

```markdown
Fill in a risk card for <PR URL>. Read only: change nothing, post nothing, message nobody. Assume the change is wrong until the code shows otherwise.

Issue: <issue URL>
Approved plan, with later changes: <text>
Guarded tests: <paths or labels, and the requirement list they come from>
Sensitive areas: <list>
Merging deploys to: <environment>
Diff: <the whole PR, or after a rebase the old and new commits to compare with `git range-diff`, and the earlier card, whose entries you mark as resolved or still true>

Read the diff, the code around it, and the tests. Reply with this card and nothing else, in 25 lines or fewer:

- Commit: <full sha you read>
- Reversible: yes or no. Name any migration, rewritten data, message sent, or public interface.
- Guarded tests: list each one touched, including through a shared fixture or helper. For each, say whether the user, the data, or an expected result changed, or only the steps to reach it.
- Guarded behaviour: does it change anything a guarded requirement covers, even though no guarded test changed? Name the requirement and the file and line.
- Sensitive areas and access: which it changes, and whether anyone can see or do more than before.
- Beyond the plan: any scope or decision the plan doesn't have.
- Defects: real ones only, each with file and line, a failing case, and a fix.
- Proof: "Done when" lines not met, new tests that would pass without the change, and any test removed or weakened.
- To disclose: new limitations, unchecked risks, manual steps before or after deployment, and how someone could abuse it.
- Look closer: anything about its size, or its overlap with open PRs, that makes this card less certain.

Write "none" where there is nothing. If you can't tell, say so; don't guess "none".
```
