"""Reads a session's first prompt, which marks run and tangent sessions."""

from __future__ import annotations

import json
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

# The first prompt sits near the start; reading the whole transcript on every call is too slow.
HEAD_BYTES = 256 * 1024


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
