#!/usr/bin/env python3
"""Denies a `git push` that could update main or master. Run by block-push-from-main.sh."""

import json
import os
import re
import sys

from hold import GIT_VALUE_FLAGS, Shell, git_output, positionals, short_flags

PROTECTED = frozenset(("main", "master"))
PUSH_VALUE_FLAGS = frozenset("-o --push-option --receive-pack --exec --repo".split())
PUSHES_EVERY_BRANCH = frozenset("--all --branches --mirror".split())
NOT_PROTECTED = "(detached or a pull request's branch)"


class PushGuard(Shell):
    """Reads the command line as the hold gate does, but looks only for pushes."""

    def __init__(self, payload: dict):
        super().__init__(payload)
        self.is_denied = False
        # Per working tree: the branch this command line switched to, and the one before it.
        self.branches: dict[str, str] = {}
        self.earlier: dict[str, str] = {}

    def held_segment(self, words: list[str]) -> None:
        # A label would stop the walk, and a later command on the line could still push.
        super().held_segment(words)
        if [os.path.basename(w) for w in words[:1]] + words[1:3] == ["gh", "pr", "checkout"]:
            self.switch_to(NOT_PROTECTED, self.cwd)

    def held_git(self, args: list[str]) -> None:
        directory = self.cwd
        while args and args[0].startswith("-"):
            if args[0] == "-C" and len(args) > 1:
                directory, args = self.path(args[1], directory), args[2:]
            else:
                args = args[2:] if args[0] in GIT_VALUE_FLAGS else args[1:]
        if not args:
            return
        verb, args = args[0], [self.expand(a) for a in args[1:]]
        if verb in ("switch", "checkout") and "--" not in args:
            self.follow_switch(verb, args, directory)
        elif verb == "push" and "--dry-run" not in args and "n" not in short_flags(args):
            self.is_denied = self.is_denied or self.updates_protected(args, directory)

    def tree(self, directory: str) -> str:
        return git_output(directory, "rev-parse", "--show-toplevel") or directory

    def branch(self, directory: str) -> str:
        on_disk = git_output(directory, "symbolic-ref", "--quiet", "--short", "HEAD") or NOT_PROTECTED
        return self.branches.get(self.tree(directory), on_disk)

    def switch_to(self, name: str, directory: str) -> None:
        tree, current = self.tree(directory), self.branch(directory)
        self.branches[tree], self.earlier[tree] = name, current

    def follow_switch(self, verb: str, args: list[str], directory: str) -> None:
        names, letters = positionals(args), short_flags(args)
        creates = letters & set("bBcC") or {"--create", "--force-create", "--orphan"} & set(args)
        if "--detach" in args or (verb == "switch" and "d" in letters):
            self.switch_to(NOT_PROTECTED, directory)
        elif "-" in args:
            on_disk = git_output(directory, "rev-parse", "--abbrev-ref", "@{-1}") or NOT_PROTECTED
            self.switch_to(self.earlier.get(self.tree(directory), on_disk), directory)
        elif names and (creates or (len(names) == 1 and self.is_branch(names[0], directory))):
            self.switch_to(names[0], directory)

    def is_branch(self, name: str, directory: str) -> bool:
        """Whether checking out this name lands on a branch; git creates one that only a remote has."""
        refs = f"refs/heads/{name}", f"refs/remotes/origin/{name}"
        return name in PROTECTED or any(git_output(directory, "show-ref", "--verify", ref) for ref in refs)

    def updates_protected(self, args: list[str], directory: str) -> bool:
        names = positionals(args, PUSH_VALUE_FLAGS)
        names_remote = not any(a == "--repo" or a.startswith("--repo=") for a in args)
        refs = [ref.lstrip("+") for ref in (names[1:] if names_remote else names)]
        targets = [re.sub(r"^(refs/)?heads/", "", ref.split(":")[-1]) for ref in refs]
        return (
            self.branch(directory) in PROTECTED
            or bool(PUSHES_EVERY_BRANCH & set(args))
            # `:` pushes every branch the remote also has.
            or ":" in refs
            # An unknown variable or a pattern can stand for main. A substitution reads as empty, and is let through.
            or any(t in PROTECTED or re.search(r"[$*]", t) for t in targets)
        )


def main() -> None:
    payload = json.load(sys.stdin)
    guard = PushGuard(payload)
    guard.held((payload.get("tool_input") or {}).get("command") or "")
    if guard.is_denied:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "This push could update main or master. Switch to a feature branch "
                                        "(git switch -c <name>), push only that branch by name, and open a PR.",
        }}))


if __name__ == "__main__":
    main()
