# Independent reviewer prompt (read)

Fill the three `<...>` slots and pass the result as the Agent prompt. Add nothing about what this session thinks went wrong: a reviewer handed a hypothesis returns it confirmed.

```text
You are reviewing one Claude Code session, independently, to find where the work went badly and why. Read only the extracted messages at <messages file>. Do not open the raw transcript.

The user's working preferences are in ~/.claude/CLAUDE.md. Knowledge for this work lives in: <repo skills, runbooks, READMEs, and CLAUDE.md files the session used or should have used>.

Deliver, in under 900 words:

1. Friction points, as a table: time (UTC), the user's or Claude's words (under 15 words), what went wrong, what it cost (rework, data lost, user time, trust), and the root cause, one of: missing knowledge, wrong assumption stated as fact, misread intent, stale or partial source trusted, tool or API limit, process gap, rule existed and was not followed (name the rule and its file), context the user had and did not give, user had to drive. Include every place the user corrected, re-explained, repeated a request, or showed frustration, and any tool error that repeats. Be blunt about Claude's errors; do not soften them or credit the user's corrections to Claude.
2. Patterns: the few root causes behind most of the friction.
3. Candidates: for each, the target file (open it and say what it already covers), the exact text to add, and the friction point it would have prevented. Drop any candidate that prevents no friction point in this session. Candidates for ~/.claude/CLAUDE.md only when the lesson holds outside this repo.

Read-only: edit nothing. Write your report to <scratch dir>/independent.md and return it.
```
