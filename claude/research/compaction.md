# Research: how Claude Code compacts context

Question: what does Claude Code do when context fills, and where can hooks in this repo change what survives? The findings shape `hooks/session-memory.py` and `hooks/context-usage-warning.py`.

Source: Claude Code 2.1.326, read from the minified JavaScript in the macOS binary (`strings` of `/opt/homebrew/Caskroom/claude-code/<version>/claude`) on 2026-12-14. Minified names such as `Pb` are given as evidence; they change between releases. **[R]** read in the source, **[I]** inferred from names or the absence of code, **[M]** measured in this machine's transcripts.

## Thresholds

The compact window is chosen in this order: `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, then `modelSettings.<model>.autoCompactWindow`, then server and experiment defaults. Every branch is capped at the model's real window, so a 1M setting on a smaller model is harmless [R, `Pb`].

| Mark | Formula | On a 1M window |
|---|---|---|
| Usable window | window − min(max output, 20k) | 980k |
| Background summary starts | 80% of usable window | 784k |
| Warning | auto compact − 20k | 947k |
| Auto compact | usable window − 13k | 967k |
| Blocked | real window − output reserve − 3k | 977k |

- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` can only lower the auto-compact mark [R, `B7`].
- When the window comes from neither env nor settings, a server flag can put compaction off until the whole-window mark if the last summary left little room [R, `tengu_auto_compact_put_off`].
- Circuit breakers stop auto compaction after repeated failures, and flag thrashing after 3 refills within 3 turns [R].

```mermaid
flowchart LR
  A["0"] --> B["200k<br/>memory doc prompt<br/>idle compaction possible"]
  B --> C["400k<br/>/compact nag"]
  C --> D["784k<br/>background summary"]
  D --> E["947k<br/>warning"]
  E --> F["967k<br/>auto compact"]
  F --> G["977k<br/>blocked"]
```

## Idle compaction

Setting `idleCompaction` (default on). A timer fires at 90% of the prompt cache's life after the last activity: about 54 minutes on the 1h cache [R, `$9r=0.9`]. It compacts when context is at least `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` (default 200k, floor 100k), the cache is the 1h one and still warm, the session is not unattended, and usage is not near a limit [R, `W9r`]. It exists because a prompt after the cache expires rewrites the whole context to the cache at full price. Messages: "Compacted using a summary written while you were away" when the background summary was reused, "Compacted while idle, before the prompt cache expired" otherwise. Whether PreCompact fires on this path is not traced.

## Paths and what each keeps

| Path | Trigger seen by hooks | Kept verbatim |
|---|---|---|
| Auto (`cDo`) | `auto` | Nothing |
| Manual `/compact [text]` (`s4n`) | `manual` | The last API round; two when the earlier one is ≤15k tokens |
| Reactive, after the API rejects a request as too long (`s4n`) | `auto` | As manual |
| Partial, "summarize from/up to here" (`tda`) | `manual` | The side not summarized |

If the summary call itself is too long, the oldest 20% of rounds are dropped, up to 3 retries; dropped rounds never reach the summary [R]. The kept tail is recorded as `preservedSegment` on the `compact_boundary` transcript row so resume can rebuild it [R].

## The summary call

A separate model call with tools denied. The model reasons in `<analysis>`, which is discarded, and answers in `<summary>` with 9 sections: request and intent, technical concepts, files and code with snippets, errors and fixes, problem solving, all user messages that are not tool results (security-relevant instructions verbatim), pending tasks, current work, and next step with verbatim quotes. The prompt honours a `## Compact Instructions` section found in context, such as in CLAUDE.md, and appends `/compact` text and PreCompact hook output as additional instructions [R].

The background summary uses a variant written for a conversation that keeps going: it replaces "Current Work" and "Next Step" with "Work Completed" and "Context for Continuing Work", so it is weaker on what was in progress when it is applied [R]. `/compact` text or PreCompact output discards a ready background summary and writes a new one [R].

```mermaid
sequenceDiagram
  participant CC as Claude Code
  participant H as Hooks
  participant M as Summary call
  CC->>H: PreCompact {trigger, custom_instructions}
  H-->>CC: stdout → extra instructions (exit 2 → abort)
  CC->>M: conversation + prompt + instructions
  M-->>CC: <summary>
  CC->>CC: write compact_boundary, re-attach context
  CC->>H: SessionStart {source: "compact"}
  H-->>CC: additionalContext, attached last
  CC->>H: PostCompact {compact_summary}
```

## Re-attached after compaction

| Item | Budget |
|---|---|
| Recently read files, newest first | 5 files, 5k tokens each, 50k total |
| Invoked skills | 5k each, 25k total |
| Plan file, skill, MCP, deferred-tool and agent listings, tasks | Not capped in the code read |
| SessionStart(compact) `additionalContext` | Last, after everything else |

CLAUDE.md comes back through the system prompt, not as an attachment [I]. The read-before-edit state is cleared, so files other than the 5 restored ones must be read again before an edit [R].

## Microcompaction

Separate from compaction and invisible to hooks. It replaces the content of old tool results with `[Old tool result content cleared]` or a pointer to a saved file, keeps the last 5, and runs only when it saves at least 20k tokens, on the main thread only [R, `joa`]. A server context hint triggers it; a long pause probably does too [I]. Messages and the record that a tool ran stay. Facts that lived only in tool output are lost, so the memory doc records facts rather than pointers to output.

## Hooks

| Event | Input | What its output does |
|---|---|---|
| PreCompact | `trigger` (`manual`, `auto`), `custom_instructions` | stdout is appended to the summary instructions; exit 2 aborts compaction, except on the reactive path when the request cannot go out otherwise [R] |
| SessionStart, matcher `compact` | `source: "compact"` | `additionalContext` becomes the last item in context [R] |
| PostCompact | `trigger`, `compact_summary` | Shown to the user only [I] |

A command hook cannot replace the summary; `tengu_compact_replaced_by_hook` belongs to the plugin `session.compact` API [R]. `.precompact.json` and `CLAUDE_CODE_DISABLE_PRECOMPACT_SKIP` govern loading transcripts on resume, not compaction [R].

## Subagents

Subagents can auto-compact [I]. PreCompact fires for them with `agent_id`, but a delegated subagent's hook output is ignored and only a block applies [R]. SessionStart(compact) is skipped for delegated subagents [R]. Whether UserPromptSubmit fires for them is not traced.

## Measured survival

58 unique compactions in 60 days of transcripts, before the PreCompact instructions existed [M]:

| Check | Result |
|---|---|
| Memory doc named before compaction | 21 |
| Doc link in the summary | 21 of 21 |
| Labelled items (`k)`) in the last 40 messages | 75 |
| Label in the summary | 42, about 56% (regex match) |
| Auto compactions under 300k on a 1M window | 19 of 38, most likely idle compaction |

The doc link survives because the user's messages name it and the summary keeps every user message. Lost labels were mostly on the assistant's open items.
