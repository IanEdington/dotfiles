"""Reads the last recorded context size from a transcript, and says when it can be out of date."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple

from session_roles import records

# Idle compaction needs at least this much context (CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS default).
IDLE_COMPACT_MIN = 200_000
# Idle compaction starts at 90% of the 1h prompt cache, 54 minutes after the last reply (research/compaction.md).
IDLE_GAP = timedelta(minutes=55)

# Enough to reach a recent assistant message without reading a session-long transcript on every prompt.
TAIL_BYTES = 256 * 1024


class Usage(NamedTuple):
    tokens: int
    model: str
    timestamp: str

    def may_predate_compaction(self) -> bool:
        """Claude Code applies an idle compaction to the next prompt after the UserPromptSubmit hooks have run."""
        return self.tokens >= IDLE_COMPACT_MIN and past_idle_gap(self.timestamp)


def past_idle_gap(timestamp: str) -> bool:
    try:
        recorded = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        return datetime.now(timezone.utc) - recorded > IDLE_GAP
    except (ValueError, TypeError):  # unreadable, or no timezone
        return False


def tail_lines(path: Path) -> list[str]:
    with path.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        start = max(0, fh.tell() - TAIL_BYTES)
        fh.seek(start)
        # Not splitlines(): it also splits on U+2028, which JSON strings can hold unescaped.
        lines = fh.read().decode("utf-8", errors="replace").split("\n")
    return lines[1:] if start else lines


def last_usage(transcript: Path) -> Usage | None:
    """The last recorded context size, or zero tokens when a compaction is more recent than any reply."""
    for record in reversed(list(records(tail_lines(transcript)))):
        if record.get("subtype") == "compact_boundary":
            # Not compactMetadata.postTokens: it runs 27k to 129k below the size the next reply records.
            return Usage(0, "", str(record.get("timestamp", "")))
        message = record.get("message")
        usage = message.get("usage") if isinstance(message, dict) else None
        if not usage:
            continue
        tokens = (
            usage.get("input_tokens", 0)
            + usage.get("cache_read_input_tokens", 0)
            + usage.get("cache_creation_input_tokens", 0)
        )
        # An API error is recorded as a reply with zero usage.
        if tokens:
            return Usage(tokens, message.get("model", ""), str(record.get("timestamp", "")))
    return None
