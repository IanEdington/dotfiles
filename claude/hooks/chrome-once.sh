#!/bin/bash
# Claude in Chrome acts with every site the user is signed into, so its first
# use in a session asks, and repeats the browser order. `ask` runs on
# PreToolUse; `mark` runs on PostToolUse, so only an approved call that ran
# stops later prompts in the same session.
mode=$1
session=$(jq -r '.session_id // "unknown"')
marker="${TMPDIR:-/tmp}/claude-chrome-once/${session}"

case "$mode" in
  ask)
    [ -e "$marker" ] && exit 0
    jq -n '{
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        permissionDecision: "ask",
        permissionDecisionReason: "Claude in Chrome uses every site you are signed into. Approve once for this session.",
        additionalContext: "Browser order: the built-in browser (mcp__Claude_Browser__*) first, then the Playwright MCP (mcp__playwright__*), and Claude in Chrome (mcp__claude-in-chrome__*) only for what neither can do. If this task fits either of those, use it instead of Chrome."
      }
    }'
    ;;
  mark)
    mkdir -p "$(dirname "$marker")" && touch "$marker"
    ;;
esac
