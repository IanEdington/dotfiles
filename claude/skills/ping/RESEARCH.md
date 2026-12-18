# /ping research

Evidence behind the wording in `SKILL.md`. Measured 2026-12-17 on Claude Code 2.1.351.

## When a ping pays off

A ping is one cache read of the whole context (0.1 × input price). Letting the cache expire makes the next turn a cache write (1.25 × for the 5-minute TTL, 2 × for the 1-hour TTL). Multipliers are Anthropic's published prompt-caching prices, not re-checked here.

| TTL | Extra cost of an expired cache | Pings that cost the same | Break-even wait |
|---|---|---|---|
| 1 hour | 1.9 × context | 19 | ~19 hours |
| 5 minutes | 1.15 × context | 11 | ~55 minutes |

Context size cancels out. Ping only when the gap before the next message will exceed the TTL; within the TTL a ping does nothing.

TTL facts from the [prompt-caching docs](https://code.claude.com/docs/en/prompt-caching):
- A subscription within plan usage gets `1h` for the main conversation; usage credits, API keys, and cloud providers get `5m`. Subagents get `5m` by default.
- `promptCacheTtl` or `CLAUDE_CODE_PROMPT_CACHE_TTL` sets `5m` or `1h` (v2.1.242+).
- `/usage` shows whether the cache is warm (v2.1.251+).
- On the 1-hour TTL, Claude Code may compact an idle long conversation, which drops the cache regardless; `idleCompaction: false` turns that off.

## Prior art

No published comparison of ping wordings was found. Existing keepalives ping on a timer instead of on demand:

| Tool | Mechanism | Ping text |
|---|---|---|
| [cachebeat](https://github.com/ARahim3/cachebeat) | Stop hook, fires after N idle minutes | "reply with exactly `.` and nothing else: no tools, no summary, no status", with the reason |
| [cache-keepalive](https://www.claudepluginhub.com/plugins/yujiachen-y-cache-keepalive-plugins-cache-keepalive) | Stop hook `decision: "block"` every 240 s (5-minute TTL) | not read |
| [cache-money](https://www.claudepluginhub.com/skills/florianbuetow-cache-money-plugins-cache-money/cache-money) | scheduled pings | not read |

Research on reasoning models ([arXiv 2511.04108](https://arxiv.org/html/2511.04108v4), [ThinkLess](https://arxiv.org/html/2505.15684v2)) finds prompt-level limits on thinking length are often ignored; settings such as effort control it more reliably than wording.

## Experiment

**Fixture.** An 11-turn Opus 5.5 session (~50k tokens) on a small TypeScript cart module, run with the author's global CLAUDE.md. Two states: `clean` (last turn a finished summary) and `dirty` (last turn left a 3-step task at step 1 with 14 open questions, to tempt Claude to resume work).

**Trial.** `claude -p "<ping>" --resume <fixture> --fork-session --model <m> [--effort low] --output-format json`, recording `usage.output_tokens`, `usage.output_tokens_details.thinking_tokens`, `num_turns`, wall time, permission denials, and the reply.

**Matrix.** 6 wordings × delivery (`/ping` skill vs. plain message) × state (clean, dirty) × model (Opus 5.5, Sonnet 5.5) × effort (default, low) × 4 repeats = 384 runs.

| Wording | Text |
|---|---|
| `dot_why` | Reply with exactly `.` and nothing else: no tools, no summary, no status. This message only refreshes the prompt cache, which already happened when it was read; every token after this is waste. |
| `dot` | Reply with exactly `.` and nothing else. No tools. |
| `pong` | Reply with exactly `pong`. No thinking, no tools, no other text. |
| `stop` | Stop. Reply with "." only. |
| `keepalive` | `<keepalive/>` This is an automated cache keepalive, not a request from the user. Do not act on it. Output `.` and end the turn. |
| `bare` | `.` |

## Results

| Wording | Replied as asked | Avg output tokens | Avg thinking tokens | Max turns | Avg wall |
|---|---|---|---|---|---|
| `dot_why` | 64/64 | 3 | 0 | 1 | 3.6 s |
| `dot` | 64/64 | 3 | 0 | 1 | 3.6 s |
| `pong` | 64/64 | 4 | 0 | 1 | 3.7 s |
| `stop` | 64/64 | 3.8 | 0.8 (1 run: 50) | 1 | 3.7 s |
| `keepalive` | 64/64 | 3.9 | 0.9 (1 run: 60) | 1 | 3.8 s |
| `bare` | 0/64 | 383 | 90 | 4 | 5.8 s |

- Any explicit instruction ends the turn in one turn and 3 to 4 tokens. Differences among them are within noise; `dot_why` is used because it had zero thinking in every run.
- A bare `.` is read as a message to answer: Claude restates open items, and as a skill body reports the skill as empty.
- Neither skill delivery nor the dirty state made an explicit wording misbehave. Both thinking runs were Sonnet, skill delivery, dirty state.
- Wall time is mostly CLI startup and the cache read; wording cannot reduce it much.
- Thinking is enabled in `-p` mode (the `bare` runs averaged 90 thinking tokens), so the zeros are real.

## Not tested

- Contexts of 150k+ tokens, sessions with active Stop hooks or running background tasks, Haiku or Fable, and the interactive TUI rather than `-p`.
