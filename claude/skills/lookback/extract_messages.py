#!/usr/bin/env python3
"""Write a session's user messages and Claude's visible replies, in order, to a text file.

Usage: extract_messages.py OUT [--transcript PATH] [--since ISO_TIMESTAMP]

Without --transcript, finds this session's JSONL under ~/.claude/projects by
$CLAUDE_CODE_SESSION_ID. Tool calls are dropped except failed tool results,
which are kept as one line each: the friction a reviewer needs is in what the
user said back, and in errors, not in tool payloads.
"""
import argparse
import json
import os
import sys
from pathlib import Path

MAX_TEXT = 4000  # one pasted log can otherwise swamp the reviewer's context
MAX_ERROR = 300

# Messages the harness injects as role "user"; none is the user speaking.
HARNESS_PREFIXES = (
    "<command-message>", "<command-name>", "<local-command", "<system-reminder>",
    "<task-notification>", "<side-sessions-event>", "Base directory for this skill:",
    "This session is being continued from a previous conversation",
)


def find_transcript() -> Path:
    session_id = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session_id:
        sys.exit("CLAUDE_CODE_SESSION_ID is unset; pass --transcript")
    matches = list(Path.home().glob(f".claude/projects/*/{session_id}.jsonl"))
    if len(matches) != 1:
        sys.exit(f"expected one transcript for {session_id}, found {len(matches)}; pass --transcript")
    return matches[0]


def texts(content, kind):
    if isinstance(content, str):
        return [content] if kind == "text" else []
    out = []
    for part in content or []:
        if not isinstance(part, dict):
            continue
        if kind == "text" and part.get("type") == "text":
            out.append(part.get("text", ""))
        if kind == "error" and part.get("type") == "tool_result" and part.get("is_error"):
            body = part.get("content")
            body = body if isinstance(body, str) else " ".join(texts(body, "text"))
            out.append(body)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--transcript")
    parser.add_argument("--since", default="")
    args = parser.parse_args()

    transcript = Path(args.transcript) if args.transcript else find_transcript()
    count = 0
    with open(transcript) as src, open(args.out, "w") as dst:
        dst.write(f"# Transcript: {transcript}\n")
        for line in src:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            stamp = entry.get("timestamp", "")
            if entry.get("isSidechain") or stamp < args.since:
                continue
            role = entry.get("type")
            content = entry.get("message", {}).get("content")
            if role == "user":
                for text in texts(content, "text"):
                    text = text.strip()
                    if text and not text.startswith(HARNESS_PREFIXES):
                        dst.write(f"\n## USER {stamp}\n{text[:MAX_TEXT]}\n")
                        count += 1
                for error in texts(content, "error"):
                    dst.write(f"  [tool error] {' '.join(error.split())[:MAX_ERROR]}\n")
            elif role == "assistant":
                for text in texts(content, "text"):
                    if text.strip():
                        dst.write(f"\n## CLAUDE {stamp}\n{text.strip()[:MAX_TEXT]}\n")
                        count += 1
    print(f"{count} messages from {transcript} -> {args.out}")


if __name__ == "__main__":
    main()
