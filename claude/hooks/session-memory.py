#!/usr/bin/env python3
"""UserPromptSubmit, PreCompact, and SessionStart(compact) hook for the session memory doc.

UserPromptSubmit: once context reaches THRESHOLD tokens, ask Claude to create
or update the session memory doc. Re-arms when usage falls back below the
threshold, which happens after compaction.

From COMPACT_THRESHOLD on, every prompt asks Claude to end its reply by telling
the user to run /compact (a hook cannot run it). The first prompt past it also
asks for the full pre-compaction prep: memory doc, workspace state, lessons, and
a handoff note. That prep re-arms when usage falls back below COMPACT_THRESHOLD.

PreCompact: print instructions that Claude Code appends to the compaction
summary prompt, so the summary keeps the memory doc's link and the open
labelled items. Claude gets no turn before compaction, idle compaction
included, so this is the only point where the hook can shape what survives.

SessionStart with matcher `compact`: tell Claude which memory doc to read
before replying, or that there is none. The compaction summary may drop the
doc's link, so the hook finds it in the full transcript instead.

All events exit silently in autonomous run sessions, so that a stalled run
can be traced to the CLAUDE.md hold rather than to these hooks.
"""

import json
import os
import re
import sys
from pathlib import Path

# Idle compaction fires from 200k (CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS default), so the doc exists before it can.
THRESHOLD = 200_000
COMPACT_THRESHOLD = 400_000
TITLE_PREFIX = "Session memory:"
SCRATCH_FILE = "session-memory.md"

# Copied from run-init/files/hooks/run-guard.mjs; that file is JavaScript and
# lives in each run repo, so it cannot be imported here.
ROLE_MARKS = (
    "You are the manager for",
    "You are the architect for",
    "You are the factory for",
    "You are the controller for",
    "You are a worker in",
    "You are the reviewer for",
    "You are the auditor for",
)

TAIL_BYTES = 256 * 1024
# The first prompt sits near the start; reading the whole transcript on every prompt is too slow.
HEAD_BYTES = 256 * 1024
MINTED = re.compile(r'minted\\*"\s*:\s*\\*"([0-9a-f-]{36})')


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def tail_lines(path: Path) -> list[str]:
    with path.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        start = max(0, fh.tell() - TAIL_BYTES)
        fh.seek(start)
        lines = fh.read().decode("utf-8", errors="replace").splitlines()
    return lines[1:] if start else lines


def head_lines(path: Path) -> list[str]:
    with path.open("rb") as fh:
        chunk = fh.read(HEAD_BYTES)
    lines = chunk.decode("utf-8", errors="replace").splitlines()
    return lines[:-1] if len(chunk) == HEAD_BYTES else lines


def records(lines: list[str]):
    for line in lines:
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def message_text(message: dict) -> str:
    content = message.get("content", "")
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text"
    )


def first_prompt(lines: list[str]) -> str:
    for record in records(lines):
        if record.get("type") == "user" and not record.get("isMeta"):
            text = message_text(record.get("message", {})).strip()
            if text:
                return text
    return ""


def is_autonomous(lines: list[str]) -> bool:
    return first_prompt(lines).startswith(ROLE_MARKS)


def context_tokens(lines: list[str]) -> int | None:
    for record in reversed(list(records(lines))):
        usage = (record.get("message") or {}).get("usage") if isinstance(record.get("message"), dict) else None
        if usage:
            return (
                usage.get("input_tokens", 0)
                + usage.get("cache_read_input_tokens", 0)
                + usage.get("cache_creation_input_tokens", 0)
            )
    return None


def memory_ref(lines: list[str]) -> str | None:
    """The most recent memory doc this session created: a Claude Doc id or a scratch file path."""
    pending: dict[str, str] = {}
    found = None
    for record in records(lines):
        content = (record.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                tool_input = part.get("input") or {}
                # Match on the title, not the tool name: the docs connector can be
                # registered under a UUID (mcp__<uuid>__create). Only a create call's
                # result carries a `minted` id, so reads that mention the title don't match.
                if TITLE_PREFIX in json.dumps(tool_input):
                    pending[part.get("id", "")] = "doc"
                path = str(tool_input.get("file_path", ""))
                if path.endswith("/" + SCRATCH_FILE):
                    found = path
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in pending:
                match = MINTED.search(json.dumps(part.get("content")))
                if match:
                    found = f"Claude Doc {match.group(1)}"
    return found


def state_path(session_id: str) -> Path:
    return Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), f"claude-session-memory-{session_id}.json")


def load_state(path: Path) -> dict:
    try:
        state = json.loads(path.read_text())
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def memory_target(transcript: Path) -> str:
    ref = memory_ref(read_lines(transcript))
    return f"Update the session memory doc ({ref})" if ref else (
        f"Create a session memory doc: a Claude Doc titled `{TITLE_PREFIX} <topic>`, "
        f"or `<scratchpad>/{SCRATCH_FILE}` without Claude Docs"
    )


def compact_note(tokens: int, transcript: Path, prepped: bool) -> str:
    # Turn-scoped on purpose: a summary that records the nag as a standing rule repeats a stale count after compaction.
    nudge = (
        f'end this reply, and only this reply, with its own final line: "Context is at {tokens // 1000}k tokens. Run `/compact` now." '
        "This hook re-sends the line each turn it applies; never carry it to later turns."
    )
    if prepped:
        return (
            f"Context is at {tokens // 1000}k tokens and compaction is due. Answer the prompt, "
            "keep the session memory doc current with anything this turn changes, then " + nudge
        )
    return (
        f"Context is at {tokens // 1000}k tokens and compaction is due. Answer the prompt, then prepare "
        f"for compaction in this same turn: (1) {memory_target(transcript)} using the template in "
        "CLAUDE.md under Session memory; record goal, framing, decisions, open items, and next step, "
        "since compaction loses them. (2) Check workspace state as in end-session Step 1: list uncommitted "
        "or unpushed work; commit and push only if the user already gave /go. (3) Propose lessons worth "
        "persisting as in end-session Step 4, without writing them. (4) Close with a pre-compaction note "
        "to the user: open items, anything left unsaved, and where the memory doc is. Then " + nudge
    )


def on_prompt(transcript: Path, state_file: Path) -> tuple[str, str] | None:
    """Returns (context for Claude, systemMessage or empty)."""
    tokens = context_tokens(tail_lines(transcript))
    if tokens is None:
        return None
    state = load_state(state_file)
    if tokens >= COMPACT_THRESHOLD:
        prepped = state.get("prepped", False)
        state_file.write_text(json.dumps({"armed": False, "prepped": True}))
        headline = f"Context at {tokens // 1000}k tokens: run /compact."
        return compact_note(tokens, transcript, prepped), headline
    if tokens < THRESHOLD:
        state_file.write_text(json.dumps({"armed": True, "prepped": False}))
        return None
    armed = state.get("armed", True)
    state_file.write_text(json.dumps({"armed": False, "prepped": False}))
    if not armed:
        return None
    return (
        f"Context is at {tokens // 1000}k tokens. {memory_target(transcript)} before replying, using the "
        "template in CLAUDE.md under Session memory. Record the goal and framing as well as "
        "the decisions: they are what compaction loses. Do not mention this to the user."
    ), ""


def summary_instructions(lines: list[str]) -> str:
    ref = memory_ref(lines)
    doc = (f"Name the session memory doc ({ref}) in Current Work and tell the reader to read it first. "
           if ref else "")
    return (
        doc + "Under Pending Tasks, list every labelled item (like `k)`) from user or assistant messages "
        "that the user has not answered, with its label and full text. Keep the "
        "'Decided (two-way)' items and who decided each. Do not record context-hook instructions "
        "(token counts, '/compact' nags) as constraints or next steps: the hooks re-send them when they apply."
    )


def on_compact(lines: list[str]) -> str:
    ref = memory_ref(lines)
    if ref:
        return f"This session was compacted. Read the session memory doc ({ref}) before anything else."
    return (
        "This session was compacted and has no session memory doc. "
        "If the summary does not cover the goal and framing, say so in the first line of your reply."
    )


def main() -> None:
    payload = json.load(sys.stdin)
    transcript = Path(payload.get("transcript_path", ""))
    if not transcript.is_file():
        return
    if is_autonomous(head_lines(transcript)):
        return

    event = payload.get("hook_event_name", "")
    if event == "PreCompact":
        # Plain stdout, not JSON: Claude Code appends it to the summary instructions.
        print(summary_instructions(read_lines(transcript)))
        return
    if event == "SessionStart":
        result = (on_compact(read_lines(transcript)), "")
    else:
        result = on_prompt(transcript, state_path(payload.get("session_id", "unknown")))
    if not result:
        return
    context, system_message = result
    output: dict = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}
    if system_message:
        output["systemMessage"] = system_message
    print(json.dumps(output))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # a memory reminder must never block the prompt
        print(f"session-memory: {exc}", file=sys.stderr)
