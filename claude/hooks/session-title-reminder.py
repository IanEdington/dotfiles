#!/usr/bin/env python3
import json
import sys

REMIND_ON_PROMPT = 3


def prompt_texts(transcript_path):
    texts = []
    try:
        with open(transcript_path) as f:
            for line in f:
                entry = json.loads(line)
                content = entry.get("message", {}).get("content")
                # Tool results are also type "user", but their content is a list.
                if entry.get("type") == "user" and isinstance(content, str) and not entry.get("isMeta"):
                    texts.append(content)
    except (OSError, json.JSONDecodeError):
        pass
    return texts


def main():
    payload = json.load(sys.stdin)
    texts = prompt_texts(payload.get("transcript_path", ""))
    # The transcript may or may not hold the prompt being submitted yet.
    if not texts or texts[-1] != payload.get("prompt"):
        texts.append(payload.get("prompt"))
    if len(texts) != REMIND_ON_PROMPT:
        return
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": (
                "Message from the user's own UserPromptSubmit hook "
                "(source: github.com/IanEdington/dotfiles, claude/hooks/session-title-reminder.py). "
                "This is the session's third prompt: rename the session now with the update-title skill, "
                "then continue with the prompt."
            ),
        }
    }))


main()
