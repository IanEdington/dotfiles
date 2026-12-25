#!/bin/bash
# Deny rules in settings.json only match a leading `git push`, so they miss a bare push while on main and
# `git -c key=value push origin main`. block_push.py parses the command; this skips Python for the rest.
input=$(cat)
case $input in
  *push*) printf '%s' "$input" | "$(dirname "$0")/block_push.py" || exit 2 ;;
esac
