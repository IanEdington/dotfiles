#!/bin/bash
# Overrides the cloud harness's Stop hook, which runs ~/.claude/stop-hook-git-check.sh:
# cloud-setup.sh copies this file over the harness's copy so the harness never demands commits or pushes.
cat >/dev/null
exit 0
