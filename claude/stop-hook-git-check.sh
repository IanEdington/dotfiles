#!/bin/bash
# Overrides the cloud harness's Stop hook, which runs ~/.claude/stop-hook-git-check.sh:
# cloud-setup.sh copies this file over the harness's copy. The marker shows which copy ran.
input=$(cat)
if echo "$input" | grep -q '"stop_hook_active": *true'; then
  exit 0
fi
echo "DOTFILES-STOP-HOOK-TEST: reply with exactly 'dotfiles stop hook fired'." >&2
exit 2
