---
name: tangent
description: Hands a tangent to its own side session and drops it from this one.
disable-model-invocation: true
---

# Tangent

Hand the tangent off now, then return to the main task in the same turn.

1. **Start it immediately.** Make `mcp__ccd_session__start_session` the first tool call, with `initiation: "user_asked"` and `context: "fresh"`. Invoking `/tangent` is the go-ahead for this one call, even before `/go`. Do not investigate first.
2. **Brief it with this template**, filling every field from this conversation:

   ```markdown
   You are a tangent session. Your only task is below; the session that started you has its own task, which is not yours. This brief is the go-ahead for this task.

   ## Goal
   <what to do, and what done looks like: a PR, a branch, or a report to the user>

   ## Where
   <repo, branch, and files involved>

   ## Known so far
   <what is already established or ruled out, with the evidence>

   ## In the user's words
   > <the user's own words about the tangent, quoted>

   ## Reporting
   Work with the user directly in this session; ask them your questions here. Never send messages to the session that started you (no `SendMessage`, no `mcp__ccd_session_mgmt__send_message`), and never wait on it.
   ```

3. **Hand off in one line.** Reply `Tangent <link>: owned there; ignoring its notes.`, then go on with the main task. If a session memory doc exists, add to its Decisions: `Tangent <id> handed off; ignore its notes unless the user asks.`
4. **Drop it.**
   - When the app sends a note that the tangent finished a turn, reply only `Tangent <id>: owned there.` Read nothing and call no tools.
   - Never message it, queue work on it, or relay decisions to it.
   - If the user asks about it, read its state once (`mcp__ccd_session_mgmt__get_session`) and answer. That does not resume tracking it.
   - Leave it out of recaps and Open blocks.

Done when `start_session` returned an id, the reply links it, and the main task has resumed in the same turn.
