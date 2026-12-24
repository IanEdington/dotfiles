#!/usr/bin/env python3
"""The hold gate: denies side-effecting tool calls until the user types /go.

  hold.py prompt  UserPromptSubmit hook: /go opens the gate, /hold closes it. In an
                  orchestrated worker, the orchestrator's message can do the same.
  hold.py check   PreToolUse hook: denies held calls while the gate is closed.
  hold.py close   Run by Claude at a new topic, or when /go finds open items.

It prevents mistakes, not deliberate workarounds. settings.json registers
`check` so that a crash blocks the call, and ~/.claude/state/hold-off disables it.
Design: docs/designs/hold-gate.md.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from session_roles import ROLE_MARKS, TANGENT_MARK, WORKER_MARK, first_prompt, head_lines

ALLOW_FILE = Path(__file__).with_name("hold_allow.txt")

READ_VERBS = frozenset(
    "get list search read fetch find count describe discover query lookup diff validate audit guide view "
    "download filter whoami".split()
)
WRITE_VERBS = frozenset(
    "create update delete send merge push write post add remove set publish edit move trash share upload cancel "
    "archive reply apply execute run replace insert append batch clear undo register invite fork complete prepare "
    "ask schedule label unlabel fire interrupt".split()
)

GH_READ_VERBS = frozenset("view list status diff checks search".split())
GH_READ_GROUPS = frozenset("status search help version completion".split())

# `test` creates real infrastructure and then destroys it.
TOFU_HELD_VERBS = frozenset("apply destroy import refresh taint untaint force-unlock test".split())
TOFU_HELD_SUBCOMMANDS = {
    "state": frozenset("mv move rm remove push replace-provider".split()),
    "workspace": frozenset("new delete".split()),
    "env": frozenset("new delete".split()),
}
TOFU_STATE_COPY_FLAGS = frozenset("migrate-state force-copy".split())

CLONE_VALUE_FLAGS = frozenset("--depth -b --branch -o --origin -c --config -j --jobs --filter --reference".split())
BRANCH_MOVERS = frozenset("commit rebase merge cherry-pick revert reset am pull".split())
TAG_LIST_FLAGS = ("-l", "--list", "--contains", "--no-contains", "--points-at", "--merged", "--no-merged", "-v")
REBASE_VALUE_FLAGS = frozenset(("--onto", "-x", "--exec", "-s", "--strategy", "-X", "--strategy-option"))
GIT_VALUE_FLAGS = frozenset(("-c", "--git-dir", "--work-tree", "--namespace"))

ASSIGNMENT = re.compile(r"([A-Za-z_]\w*)=(.*)", re.S)
HEREDOC = re.compile(r"(<<-?[ \t]*(['\"]?)([\w-]+)\2[^\n]*\n)(?:.*?\n)??[ \t]*\3[ \t]*(?=\n|\Z|\))", re.S)
KEYWORDS = frozenset("then do else elif if while until time export ! {".split())
# Commands that run the command in their arguments, each with its options that take the next word as a value.
RUNNERS = {
    "sudo": frozenset("-u --user -g --group -h --host -p --prompt -C --close-from -D --chdir -R --chroot "
                      "-r --role -t --type -T --command-timeout -U --other-user".split()),
    "env": frozenset("-u --unset -C --chdir -P -S --split-string".split()),
    "command": frozenset(),
    "exec": frozenset(("-a",)),
    "nohup": frozenset(),
    "xargs": frozenset("-n --max-args -I -J -L --max-lines -P --max-procs -s --max-chars -d --delimiter "
                       "-E -a --arg-file -R -S".split()),
    "timeout": frozenset("-s --signal -k --kill-after".split()),
    "nice": frozenset("-n --adjustment".split()),
}
RUNNER_DIRECTORY_FLAGS = {"sudo": ("-D", "--chdir"), "env": ("-C", "--chdir")}
# tfwithsecrets.sh passes its arguments to tofu.
TOFU = frozenset("tofu terraform tfwithsecrets.sh".split())
SHELLS = frozenset("bash sh zsh".split())
# Stands in for a directory that `mktemp` will create.
MKTEMP = "/tmp/hold-mktemp"


def state_file(session_id: str) -> Path:
    if not session_id or "/" in session_id:
        raise ValueError("no session id")
    return Path.home() / ".claude" / "session-env" / session_id / "hold"


# --- prompt ---------------------------------------------------------------


def typed_command(prompt: str) -> str | None:
    """/go or /hold at the start of the prompt, the only place where the harness loads the skill."""
    found = re.match(r"\s*/(go|hold)(?!\S)", prompt)
    return found[1] if found else None


# The app writes `from`, so a sender cannot forge it. Anchored, so a quoted message never counts.
SESSION_MESSAGE = re.compile(
    r"\s*(?:Another Claude session sent a message:\s*)?<cross-session-message from=\"([^\"\n]+)\"[^\n]*>\n(.*)", re.S
)


def orchestrator_of(brief: str) -> str | None:
    """The session id that a worker's brief names as its orchestrator."""
    found = re.search(r"^Orchestrator: [`<]?(local_[\w-]+)[`>]?[ \t]*$", brief, re.M) if brief.startswith(WORKER_MARK) else None
    return found[1] if found else None


def orchestrator_command(payload: dict) -> str | None:
    """/go or /hold at the start of a message from this worker's own orchestrator."""
    found = SESSION_MESSAGE.match(payload.get("prompt") or "")
    transcript = Path(payload.get("transcript_path") or "/nonexistent")
    if not found or not transcript.is_file():
        return None
    return typed_command(found[2]) if found[1] == orchestrator_of(first_prompt(head_lines(transcript))) else None


def on_prompt(payload: dict) -> None:
    command = typed_command(payload.get("prompt") or "") or orchestrator_command(payload)
    if not command:
        return
    path = state_file(payload.get("session_id", ""))
    if command == "go":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    else:
        path.unlink(missing_ok=True)


# --- classification: each returns the held action's label, or None ----------


def scratch_roots(payload: dict) -> list[str]:
    roots = ["/tmp"]
    roots += [r for r in (payload.get("scratchpad_dir"), os.environ.get("TMPDIR")) if r]
    return [r for r in map(os.path.realpath, roots) if r != "/"]


def is_scratch(path: str, payload: dict) -> bool:
    real = os.path.realpath(path)
    return any(real == root or real.startswith(root + "/") for root in scratch_roots(payload))


def held_edit(payload: dict) -> str | None:
    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    path = os.path.realpath(os.path.join(payload.get("cwd") or "/", os.path.expanduser(raw)))
    projects = os.path.realpath(Path.home() / ".claude" / "projects")
    if is_scratch(path, payload) or re.match(re.escape(projects) + r"/[^/]+/memory/", path):
        return None
    return f"Edit {path}"


def held_mcp(tool_name: str) -> str | None:
    tool = tool_name.split("__", 2)[-1]
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", tool).lower().replace("-", "_").split("_")
    verb = next((w for w in words if w in READ_VERBS or w in WRITE_VERBS), None)
    return None if verb in READ_VERBS else tool_name


def closing(text: str, start: int, end: str) -> int:
    """Index of the unquoted `end` that closes a substitution or subshell opened before `start`."""
    i, depth = start, 0
    while i < len(text):
        char = text[i]
        if char == "\\":
            i += 1
        elif char == end and depth == 0:
            return i
        elif char == "'" and end == ")":
            i = text.find("'", i + 1) if "'" in text[i + 1:] else len(text)
        elif char == '"' and end == ")":
            i = closing(text, i + 1, '"')
        elif text.startswith("$(", i):
            i = closing(text, i + 2, ")")
        elif char == "(" and end == ")":
            depth += 1
        elif char == ")" and end == ")":
            depth -= 1
        i += 1
    return len(text)


class Lexer:
    """Splits a shell line into words, operators, and substitutions, dropping quotes, comments, and redirects."""

    def __init__(self, command: str):
        self.text = HEREDOC.sub(r"\1", command.replace("\\\n", " "))
        self.tokens: list[tuple[str, str]] = []
        self.word: str | None = None
        self.is_redirect_target = False

    def end_word(self) -> None:
        if self.word is not None and not self.is_redirect_target:
            self.tokens.append(("word", self.word))
        if self.word is not None:
            self.is_redirect_target = False
        self.word = None

    def add(self, text: str) -> None:
        self.word = (self.word or "") + text

    def substitution(self, i: int) -> int:
        """Records the `$(...)` or backtick substitution at i; returns the index after it."""
        start, end = (i + 2, ")") if self.text[i] == "$" else (i + 1, "`")
        stop = closing(self.text, start, end)
        inner = self.text[start:stop]
        self.tokens.append(("substitution", inner))
        self.add(MKTEMP if inner.split()[:1] == ["mktemp"] else "")
        return stop + 1

    def double_quoted(self, i: int) -> int:
        self.add("")
        while i < len(self.text) and self.text[i] != '"':
            if self.text[i] == "\\":
                self.add(self.text[i + 1:i + 2])
                i += 2
            elif self.text[i] == "`" or self.text.startswith("$(", i):
                i = self.substitution(i)
            else:
                self.add(self.text[i])
                i += 1
        return i + 1

    def run(self) -> list[tuple[str, str]]:
        text, i = self.text, 0
        while i < len(text):
            char = text[i]
            redirect = re.compile(r"&?>[>&|]?|<<?<?[&>-]?").match(text, i)
            if char == "\\":
                self.add(text[i + 1:i + 2])
                i += 2
            elif char == "'":
                stop = text.find("'", i + 1)
                stop = len(text) if stop < 0 else stop
                self.add(text[i + 1:stop])
                i = stop + 1
            elif char == '"':
                i = self.double_quoted(i + 1)
            elif char == "`" or text.startswith("$(", i):
                i = self.substitution(i)
            elif char == "#" and self.word is None:
                stop = text.find("\n", i)
                i = len(text) if stop < 0 else stop
            elif redirect and not text.startswith(("<(", ">("), i):
                if self.word is not None and self.word.isdigit():
                    self.word = None
                self.end_word()
                self.is_redirect_target = True
                i = redirect.end()
            elif char in " \t\r;&|()\n":
                self.end_word()
                if char not in " \t\r":
                    self.is_redirect_target = False
                    self.tokens.append(("operator", char))
                i += 1
            else:
                self.add(char)
                i += 1
        self.end_word()
        return self.tokens


def positionals(args: list[str], value_flags: frozenset = frozenset()) -> list[str]:
    result, skip = [], False
    for arg in args:
        if skip:
            skip = False
        elif arg in value_flags:
            skip = True
        elif not arg.startswith("-"):
            result.append(arg)
    return result


def flag_value(args: list[str], names: tuple[str, ...]) -> str | None:
    """The value of the first of these flags, written `-C dir`, `-Cdir`, `--cd dir`, or `--cd=dir`."""
    for i, arg in enumerate(args):
        for name in names:
            if arg == name:
                return args[i + 1] if i + 1 < len(args) else None
            if arg.startswith(name + "=" if name.startswith("--") else name):
                return arg[len(name):].removeprefix("=")
    return None


def short_flags(args: list[str]) -> set[str]:
    return {letter for a in args if re.fullmatch(r"-[A-Za-z]+", a) for letter in a[1:]}


def git_output(directory: str, *args: str) -> str | None:
    done = subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True, timeout=5)
    return done.stdout.strip() if done.returncode == 0 else None


class Shell:
    """Follows the directory, variables, and checked-out branches through one command line."""

    def __init__(self, payload: dict):
        self.payload = payload
        self.previous = self.cwd = payload.get("cwd") or "/"
        self.variables = {**os.environ, "PWD": self.cwd}
        # Directories this command line creates or switches, whose state on disk is not yet what the command will see.
        self.new_repos: list[str] = []
        self.new_detached: list[str] = []
        self.switched: set[str] = set()

    def expand(self, word: str) -> str:
        return re.sub(r"\$\{?(\w+)\}?", lambda m: self.variables.get(m[1], m[0]), word)

    def path(self, word: str, base: str | None = None) -> str:
        return os.path.normpath(os.path.join(base or self.cwd, os.path.expanduser(self.expand(word))))

    def change_directory(self, directory: str) -> None:
        self.previous, self.cwd = self.cwd, directory
        self.variables["PWD"] = directory

    def held(self, command: str) -> str | None:
        words: list[str] = []
        outer: list[str] = []
        for kind, text in [*Lexer(command).run(), ("operator", ";")]:
            if kind == "word":
                words.append(text)
                continue
            if kind == "substitution":
                label = self.held_in_subshell(text)
            else:
                label = self.held_segment(words)
                words = []
                if text == "(":
                    outer.append(self.cwd)
                elif text == ")" and outer:
                    self.change_directory(outer.pop())
            if label:
                return label
        return None

    def held_in_subshell(self, command: str) -> str | None:
        here = self.cwd
        label = self.held(command)
        self.change_directory(here)
        return label

    def held_segment(self, words: list[str]) -> str | None:
        while words:
            assignment = ASSIGNMENT.fullmatch(words[0])
            if assignment:
                self.variables[assignment[1]] = self.expand(assignment[2])
            elif os.path.basename(words[0]) in RUNNERS:
                return self.held_runner(os.path.basename(words[0]), words[1:])
            elif words[0] not in KEYWORDS:
                break
            words = words[1:]
        if not words:
            return None
        name, args = os.path.basename(words[0]), words[1:]
        if name == "cd":
            self.change_directory(self.previous if args[:1] == ["-"] else self.path((positionals(args) or ["~"])[0]))
        elif name == "eval":
            return self.held(" ".join(args))
        elif name in SHELLS:
            script = next((i for i, a in enumerate(args) if re.fullmatch(r"-[a-z]*c", a)), None)
            if script is not None and script + 1 < len(args):
                return self.held_in_subshell(args[script + 1])
            while args and args[0][0:1] in ("-", "+"):
                args = args[2:] if re.fullmatch(r"[-+][A-Za-z]*[oO]|--rcfile|--init-file", args[0]) else args[1:]
            return self.held_script(args)
        elif name in ("source", "."):
            return self.held_script(args)
        elif name == "mise":
            return self.held_mise(args)
        elif name == "find":
            action = next((i for i, a in enumerate(args) if a in ("-exec", "-execdir")), None)
            return None if action is None else self.held_segment(args[action + 1:])
        elif name == "git":
            return self.held_git(args)
        elif name == "gh":
            return held_gh(args)
        elif name in TOFU:
            return held_tofu(name, args)
        return None

    def held_script(self, args: list[str]) -> str | None:
        return self.held_segment(args) if args and os.path.basename(args[0]) in TOFU else None

    def held_in_directory(self, directory: str | None, words: list[str]) -> str | None:
        here = self.cwd
        if directory is not None:
            self.change_directory(self.path(directory))
        label = self.held_segment(words)
        self.change_directory(here)
        return label

    def held_runner(self, name: str, args: list[str]) -> str | None:
        start = 0
        while start < len(args) and args[start].startswith("-"):
            start += 2 if args[start] in RUNNERS[name] else 1
            if args[start - 1] == "--":
                break
        options, words = args[:start], args[start:]
        if name == "command" and short_flags(options) & set("vV"):
            return None
        if name == "timeout":
            words = words[1:]
        return self.held_in_directory(flag_value(options, RUNNER_DIRECTORY_FLAGS.get(name, ())), words)

    def held_mise(self, args: list[str]) -> str | None:
        """Checks the command after `--`, or in `-c`. Words before `--` are tool names, such as `tofu@1.9`."""
        split = args.index("--") if "--" in args else len(args)
        options, words = args[:split], args[split + 1:]
        if positionals(options, frozenset(("-C", "--cd")))[:1] not in (["exec"], ["x"]):
            return None
        if not words:
            script = next((i for i, a in enumerate(options) if re.fullmatch(r"-[A-Za-z]*c|--command", a)), None)
            command = flag_value(options, ("--command",)) if script is None else " ".join(options[script + 1:script + 2])
            words = ["eval", command] if command else []
        return self.held_in_directory(flag_value(options, ("-C", "--cd")), words)

    def held_git(self, args: list[str]) -> str | None:
        directory = self.cwd
        while args and args[0].startswith("-"):
            if args[0] == "-C" and len(args) > 1:
                directory, args = self.path(args[1], directory), args[2:]
            else:
                args = args[2:] if args[0] in GIT_VALUE_FLAGS else args[1:]
        if not args:
            return None
        verb, args = args[0], args[1:]
        names, flags, letters = positionals(args), set(args), short_flags(args)
        if flags & {"--help", "--dry-run"}:
            return None
        if verb == "push":
            return None if "n" in letters else "git push"
        self.track(verb, args, directory)
        if verb in BRANCH_MOVERS:
            names_branch = verb == "rebase" and len(positionals(args, REBASE_VALUE_FLAGS)) > 1
            held = names_branch or self.on_branch(directory)
        elif verb == "branch":
            held = bool(letters & set("dDfmMC") or flags & {"--delete", "--force", "--move"})
        elif verb in ("checkout", "worktree"):
            held = "B" in letters
        elif verb == "switch":
            held = "C" in letters or "--force-create" in flags
        elif verb == "tag":
            held = bool(names) and not any(a.split("=")[0] in TAG_LIST_FLAGS or a.startswith("-n") for a in args)
        else:
            held = verb == "update-ref"
        return f"git {verb}" if held and not self.is_scratch_repo(directory) else None

    def track(self, verb: str, args: list[str], directory: str) -> None:
        """Records what this git command changes that later commands on the same line depend on."""
        names, letters = positionals(args), short_flags(args)
        detaches = "--detach" in args or "d" in letters
        if verb == "init":
            self.new_repos.append(self.path(names[-1], directory) if names else directory)
        elif verb == "clone" and names:
            names = positionals(args, CLONE_VALUE_FLAGS)
            self.new_repos.append(self.path(names[1] if len(names) > 1 else Path(names[0]).stem, directory))
        elif verb == "worktree" and names[:1] == ["add"] and len(names) > 1 and not letters & set("bB"):
            # Without --detach, git still detaches when the start point is a remote branch.
            if detaches or (len(names) > 2 and git_output(directory, "show-ref", "--verify", f"refs/remotes/{names[2]}")):
                self.new_detached.append(self.path(names[1], directory))
        elif verb == "switch" or (verb == "checkout" and not {"--", "--ours", "--theirs"} & set(args)):
            # None when git cannot resolve the name: it then creates a branch from the remote's.
            ref = git_output(directory, "rev-parse", "--symbolic-full-name", names[0]) if names else None
            is_branch = ref is None or ref.startswith("refs/heads/") or letters & set("bBcCt")
            if is_branch and not detaches:
                self.switched.add(directory)

    def on_branch(self, directory: str) -> bool:
        if directory in self.switched:
            return True
        if not os.path.isdir(directory):
            return not self.is_under(directory, self.new_detached)
        if git_output(directory, "symbolic-ref", "--quiet", "HEAD") is not None:
            return True
        # HEAD is detached during a rebase, but finishing it moves the branch named here.
        for state in ("rebase-merge", "rebase-apply"):
            head_name = Path(directory, git_output(directory, "rev-parse", "--git-path", f"{state}/head-name") or "")
            if head_name.is_file() and head_name.read_text().startswith("refs/heads/"):
                return True
        return False

    def is_under(self, directory: str, parents: list[str]) -> bool:
        return is_scratch(directory, self.payload) and any(
            directory == p or directory.startswith(p + "/") for p in parents
        )

    def is_scratch_repo(self, directory: str) -> bool:
        """A throwaway repo has its .git in scratch; a scratch worktree shares the real repo's .git."""
        if self.is_under(directory, self.new_repos):
            return True
        if not os.path.isdir(directory):
            return False
        common = git_output(directory, "rev-parse", "--git-common-dir")
        return common is not None and is_scratch(os.path.join(directory, common), self.payload)


def held_gh(args: list[str]) -> str | None:
    if {"--help", "-h", "--version"} & set(args):
        return None
    words = positionals(args, frozenset(("-R", "--repo")))
    if not words or words[0] in GH_READ_GROUPS:
        return None
    if words[0] == "api":
        return held_gh_api(args)
    if len(words) > 1 and words[1] in GH_READ_VERBS:
        return None
    return " ".join(["gh", *words[:2]])


def held_gh_api(args: list[str]) -> str | None:
    method, has_body = None, False
    for i, arg in enumerate(args):
        if arg in ("-X", "--method"):
            method = args[i + 1] if i + 1 < len(args) else ""
        elif arg.startswith("--method="):
            method = arg.split("=", 1)[1]
        elif re.match(r"-X\w", arg):
            method = arg[2:]
        elif re.match(r"-[fF]|--(field|raw-field|input)(=|$)", arg):
            has_body = True
    if "graphql" in args:
        text = " ".join(args)
        return "gh api graphql" if "mutation" in text or "--input" in text or "query=@" in text else None
    method = (method or ("POST" if has_body else "GET")).upper()
    return None if method == "GET" else f"gh api {method}"


def held_tofu(name: str, args: list[str]) -> str | None:
    flags = {a.lstrip("-").split("=")[0] for a in args if a.startswith("-")}
    words = positionals(args)
    if not words or flags & {"help", "h", "version"}:
        return None
    verb, subcommand = words[0], (words[1:] or [""])[0]
    if verb in TOFU_HELD_VERBS or (verb == "init" and flags & TOFU_STATE_COPY_FLAGS):
        return f"{name} {verb}"
    creates_workspace = subcommand == "select" and "or-create" in flags
    if creates_workspace or subcommand in TOFU_HELD_SUBCOMMANDS.get(verb, ()):
        return f"{name} {verb} {subcommand}"
    return None


def classify(payload: dict) -> str | None:
    tool = payload.get("tool_name", "")
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        label = held_edit(payload)
    elif tool == "Bash":
        label = Shell(payload).held((payload.get("tool_input") or {}).get("command", ""))
    elif tool.startswith("mcp__"):
        label = held_mcp(tool)
    else:
        label = None
    return None if label is None or is_allowed(label) else label


def is_allowed(label: str) -> bool:
    lines = (line.strip() for line in ALLOW_FILE.read_text(encoding="utf-8").splitlines())
    return any(label == line or fnmatch.fnmatchcase(label, line) for line in lines if line and not line.startswith("#"))


# --- check ------------------------------------------------------------------


def is_exempt_session(payload: dict) -> bool:
    # A scheduled task started this session, so nobody is there to type /go.
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "remote_trigger":
        return True
    # A subagent's payload carries its parent's transcript_path, so it inherits the parent's exemption.
    transcript = Path(payload.get("transcript_path") or "/nonexistent")
    return transcript.is_file() and first_prompt(head_lines(transcript)).startswith((*ROLE_MARKS, TANGENT_MARK))


def deny_reason(label: str) -> str:
    return (
        f"Held until /go: `{label}`. (~/.claude/hooks/hold.py, CLAUDE.md \"Hold until /go\".) "
        "If this is part of the work, list it under Open as ready for /go; an answer to a question is not /go. "
        "Only if it changes nothing outside this session and research needs it: tell the user which open question it answers and "
        f"propose the line `{label}` for hooks/hold_allow.txt. Do not reach it another way."
    )


def check(payload: dict) -> None:
    if state_file(payload.get("session_id", "")).exists() or is_exempt_session(payload):
        return
    label = classify(payload)
    if label:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": deny_reason(label),
        }}))


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "close":
        state_file(os.environ.get("CLAUDE_CODE_SESSION_ID", "")).unlink(missing_ok=True)
        print("Hold is back.")
    elif command == "prompt":
        on_prompt(json.load(sys.stdin))
    elif command == "check":
        check(json.load(sys.stdin))
    else:
        sys.exit("usage: hold.py prompt|check|close")


if __name__ == "__main__":
    main()
