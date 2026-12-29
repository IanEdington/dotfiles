"""Reads a session's first prompt, which marks run, tangent, and orchestrated worker sessions."""

from __future__ import annotations

import json
import re
from pathlib import Path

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
# The brief that skills/tangent/SKILL.md gives a tangent session.
TANGENT_MARK = "You are a tangent session"
# The brief that skills/orchestrate gives a worker.
WORKER_MARK = "You are an orchestrated worker"

# The desktop app puts these ahead of the prompt, for example in a git worktree.
LEADING_REMINDERS = re.compile(r"(?:\s*<system-reminder>.*?</system-reminder>)+", re.S)

# The desktop app puts the `background` of start_session ahead of its `prompt`.
BACKGROUND = re.compile(r"Background \(from the session that started this one\):\n.*?\n\nTask:\n", re.S)

# The first prompt sits near the start; reading the whole transcript on every call is too slow.
HEAD_BYTES = 256 * 1024


def head_lines(path: Path) -> list[str]:
    with path.open("rb") as fh:
        chunk = fh.read(HEAD_BYTES)
    # Not splitlines(): it also splits on U+2028, which JSON strings can hold unescaped.
    lines = chunk.decode("utf-8", errors="replace").split("\n")
    return lines[:-1] if len(chunk) == HEAD_BYTES else lines


def records(lines: list[str]):
    for line in lines:
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            yield record


def message_text(message: dict) -> str:
    content = message.get("content", "")
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text"
    )


def strip_app_text(text: str) -> str:
    """Removes what the desktop app puts ahead of the prompt."""
    for lead in (LEADING_REMINDERS, BACKGROUND):
        found = lead.match(text)
        text = (text[found.end():] if found else text).strip()
    return text


def first_prompt(lines: list[str]) -> str:
    for record in records(lines):
        if record.get("type") == "user" and not record.get("isMeta"):
            text = strip_app_text(message_text(record.get("message", {})))
            if text:
                return text
    return ""
