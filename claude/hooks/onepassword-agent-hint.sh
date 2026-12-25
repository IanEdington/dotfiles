#!/bin/bash
input=$(cat)
command=$(jq -r '.tool_input.command // ""' <<<"$input")
grep -qE '(^|[;&|[:space:]])git[[:space:]]' <<<"$command" || exit 0
# Agent failures land on stderr (PostToolUse) or in .error (PostToolUseFailure); stdout is skipped so
# printing a file that contains these strings doesn't trigger it.
output=$(jq -r '[.tool_response.stderr?, .error?] | map(select(. != null)) | join("\n")' <<<"$input")

if grep -qE '1Password: (agent returned an error|failed to fill whole buffer)|signing failed for .* from agent|communication with agent failed' <<<"$output"; then
  jq -n --arg event "$(jq -r '.hook_event_name // "PostToolUse"' <<<"$input")" '{
    hookSpecificOutput: {
      hookEventName: $event,
      additionalContext: "Git failed because the 1Password SSH agent did not answer (1Password is likely locked). If your brief gives a fallback, use it. Otherwise run `open -a 1Password` to bring up the unlock prompt, ask the user to unlock it, then retry the same command. If the user or your brief allows unsigned commits, put `-c commit.gpgsign=false` after `git` instead; otherwise never disable commit signing. Never switch identities to work around this."
    }
  }'
fi
