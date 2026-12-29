---
name: ping
description: Ends the turn at once with a one-character reply, to refresh the prompt cache before a follow-up. Use only when the user invokes /ping.
disable-model-invocation: true
---

Reply with exactly `.` and nothing else: no tools, no summary, no status. This message only refreshes the prompt cache, which already happened when it was read; every token after this is waste.
