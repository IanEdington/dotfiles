# Claude Code config

Personal, cross-workspace Claude Code configuration. One source of truth, two
delivery mechanisms:

- **macOS (local)**: `./install` symlinks `~/.claude` to this directory.
  Edits here are live immediately, and anything Claude Code writes at runtime
  (sessions, caches, `policy-limits.json`, `stats-cache.json`) lands in this
  directory but is kept out of git by the `.gitignore` blocklist. A new
  untracked file in `git status` means Claude Code grew a new runtime file:
  decide to track it or add it to the blocklist. Never track
  `.credentials.json`.
- **Cloud**: each cloud environment's setup script (web UI) runs the
  [snippet below](#cloud-environment-setup-script), which fetches
  `cloud-setup.sh`. That script downloads the repo tarball (tracked files
  only) and copies `claude/` over `~/.claude`, coexisting with the
  runtime-managed files already there.

## Cloud environment setup script
Claude dotfiles bootstrap, always tracking main. Bump
`REBUILD_ENVIRONMENT_BUMP` to rebuild this environment's cached image now;
otherwise it refreshes on its own within ~7 days. The bump rides on the URL
as a query param, which also skips any stale CDN copy of the raw file.
Download-then-run (not curl|bash) so a failed fetch reaches the else branch.

Paste this into the environment's setup script field in the Claude Code web
UI:

```bash
REBUILD_ENVIRONMENT_BUMP=1
if curl -fsSL "https://raw.githubusercontent.com/IanEdington/dotfiles/main/claude/cloud-setup.sh?v=${REBUILD_ENVIRONMENT_BUMP}" -o /tmp/dotfiles-cloud-setup.sh; then
  bash /tmp/dotfiles-cloud-setup.sh
else
  mkdir -p ~/.claude
  printf 'Tell the user: dotfiles cloud-setup.sh could not be fetched (bump %s); this session runs with default config.\n' "${REBUILD_ENVIRONMENT_BUMP}" > ~/.claude/CLAUDE.md
fi
```

### Network

Limited, with package registries and MCP server hosts on. GitHub hosts,
`raw.githubusercontent.com` included, are reachable without listing them, so
the snippet needs no allowed hosts. Add only hosts a repo's build provably
fetches; use the Full Access environment for one-off tasks that need more.

### Per-repo environments

Each repo with its own setup gets a personal environment named after it, so
it is easy to find in the environment picker. Its setup script is the snippet
above, unchanged, followed by the repo's own steps. Repo-specific setup never
goes on Default, which every repo uses.

The `dotfiles` environment, for this repo, adds shellcheck:

```bash
(apt-get update -qq && apt-get install -y -qq shellcheck) || echo "dotfiles: shellcheck install failed" >> ~/.cloud-setup-errors.log
exit 0
```

`apt-get install` fails without the `apt-get update`: the image ships no
package lists.

### Updating environments

The setup script runs once per environment, then the filesystem snapshot is
cached. The cache rebuilds only when the setup script text or network access
changes, or after roughly seven days. Environment variables do not trigger a
rebuild, so the bump lives in the script. Since the snippet tracks main,
every rebuild picks up the latest config, so pushed changes propagate
everywhere within a week with no action.

To rebuild an environment now: push to main, then ask Claude in a session on
that environment to "rebuild <environment>". It increments `REBUILD_ENVIRONMENT_BUMP`
with `update_environment` (one approval card), and the next session builds
fresh. `update_environment` edits only the environment the session runs in;
for another, bump the number in Settings. To pin an exact version instead,
`export DOTFILES_REF=<tag or SHA>` before the curl line and use the ref in the
URL; cloud-setup.sh downloads the tarball at `DOTFILES_REF` (default main).

## What lives where

| Concern | Where | Why |
| --- | --- | --- |
| Preferences, instructions | `CLAUDE.md` | Read on every session start |
| Container-specific instructions | `claude-local.md`, `claude-cloud.md`, `claude-box.md` | `CLAUDE.md` imports `claude-environment.md`, a gitignored symlink to one variant: `install` links local (box when `CLAUDE_BOX=true`), `cloud-setup.sh` links cloud (box when `CLAUDE_BOX=true`) |
| Git author identity (cloud) | `SessionStart` hook in `settings.json` | The harness writes `~/.gitconfig` after the setup script runs |
| Permissions, hooks, attribution | `settings.json` | Enforced by the harness, not the model |
| Keybindings | `keybindings.json` | |
| Plugins | `extraKnownMarketplaces` and `enabledPlugins` in `settings.json` | One declaration for macOS and cloud; `cloud-setup.sh` installs every enabled plugin before Claude starts (GitHub marketplaces only), macOS still needs `claude plugin install <name>@<marketplace>` |
| MCP servers | `~/.claude.json` via `claude mcp add` (macOS), per-repo `.mcp.json` (cloud; Playwright needs the flags in `claude-cloud.md`) | settings.json does not load MCP servers |
| Vim mode | `editorMode` in `settings.json` | |
| Context usage warnings | `UserPromptSubmit` hook in `settings.json` | Cloud sessions have no status line |
| `.env` / `.envrc` secrets | `PreToolUse` hook `hooks/block-env-files.sh`; `bin/env-keys`, `bin/env-value`, `bin/env-set`, and `bin/env-unset` list, read, write, and remove entries without printing values | Keeps secret values out of local transcripts |
| No pushes to `main` / `master` | `permissions.deny` in `settings.json` for named targets; `PreToolUse` hook `hooks/block-push-from-main.sh` (parses with `hooks/block_push.py`) for any push while `main` or `master` is checked out, and any that names one | Deny rules match a leading `git push`, so they miss a bare one and `git -c … push origin main` |
| No side effects before `/go` | `PreToolUse` and `UserPromptSubmit` hook `hooks/hold.py`; `hooks/hold_allow.txt` lists what passes; `mkdir -p ~/.claude/state && touch ~/.claude/state/hold-off` disables it | An agent that believes it is authorized reads the prose rule as satisfied. Design: [`docs/designs/hold-gate.md`](../docs/designs/hold-gate.md) |
| Staging another session's files | `PreToolUse` hook `hooks/block-dir-add.sh`, local only | Local sessions can share a checkout; `git add <dir>`, `.`, or `-A` is denied when it would stage untracked files not named explicitly |
| 1Password SSH agent failures | `PostToolUse` hook `hooks/onepassword-agent-hint.sh` | Stops Claude from disabling commit signing when 1Password is locked, unless the user or a worker's brief allows unsigned commits |
| PR check-in timing | `PostToolUse` hook `hooks/pr-followup-hint.sh`, cloud only | Injected after `git push`; keeps one check-in pending, 50 minutes after the latest push; the desktop app forbids scheduling check-ins |
| Remote Control | `remoteControlAtStartup` in `settings.json` | A local session has a claude.ai link only when Remote Control is on |
| Session link in PRs | `PostToolUse` hook `hooks/pr-session-link.py`, local only | The desktop app leaves the link out of its PR attribution; the hook edits it into the body after `gh pr create` or a GitHub connector's `create_pull_request`. It reads the ID from `~/.claude/sessions/*.json`, an undocumented file |

`~/.claude.json` also holds OAuth state and per-project trust; it is managed
by Claude Code and not safe to edit directly. Go through `claude mcp add` /
`/config` instead.

## settings.json notes

- `attribution: { commit: "", pr: "" }` suppresses the Claude byline;
  `includeCoAuthoredBy: false` is the deprecated spelling kept for older CLI
  versions.
- Pushes to origin main/master, including force pushes, are denied outright
  (`permissions.deny`). This is the enforceable version of the Git rule in
  CLAUDE.md.
- The macOS notification hook is guarded by `uname`, so it is a no-op on
  Linux cloud sessions.
- The `SessionStart` hook points the harness gitconfig at
  `git-identity.config`, which owns the cloud git author identity and
  documents how to add per-repo overrides. It fires only when the identity is
  the Anthropic cloud default, so it is a no-op on macOS — necessary, because
  a `git config --global` write there creates `~/.gitconfig`, which git
  prefers over `~/.config/git/config` and would shadow the symlinked config.
  It has to be a hook rather than a line in `cloud-setup.sh`: the harness
  writes `~/.gitconfig` after the setup script finishes.
- The `UserPromptSubmit` hook runs `hooks/context-usage-warning.py`, which
  warns once at 50% and once at 80% of the context window, and again if usage
  drops below a threshold and climbs back. It stays silent when an idle
  compaction can be pending: last recorded size 200k or more, and over 55
  minutes old. Both context hooks read usage through `hooks/context_usage.py`,
  which skips the zero-usage replies that API errors leave, and re-arms both
  hooks without a reminder when a compaction is more recent than any reply. Cloud sessions
  render no status line, so this is the only ambient signal that context is
  filling. Hook input carries no token counts, so the script derives usage
  from the last assistant message in the transcript (input + cache read +
  cache creation) and divides by a per-model window, overridable with
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW`. A model missing from the map falls back
  to 200k and says so in the warning, so an early alert explains itself rather
  than looking broken. The warning goes out on two channels because `systemMessage`
  alone renders as a collapsed "Claude Code notices" row in the web UI, which
  is easy to miss: `additionalContext` asks Claude to lead its next reply with
  the same line, putting it in the main message flow. The other two hook
  output channels were tested in a cloud session and rejected: `exit 2` is
  unmissable but erases the prompt it interrupts, and `terminalSequence` is
  discarded entirely, escape codes and plain text alike.
- `hooks/session-memory.py` runs on `UserPromptSubmit`, `PreCompact`, and on
  `SessionStart` with matcher `compact`. At 200k tokens it asks Claude once to
  create or update the session memory doc (see CLAUDE.md, Session memory), and
  re-arms when usage drops below 200k after compaction. 200k is where idle
  compaction starts (`CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`), so the doc exists
  before a session left idle for about 54 minutes compacts. From 400k it asks, on every
  prompt, that the reply end by telling the user to run `/compact` (hooks cannot
  run it), sent also as a `systemMessage`. The first prompt past 400k also asks
  for the pre-compaction prep: memory doc, workspace state and lessons from
  end-session Steps 1 and 4, and a handoff note; that prep re-arms below 400k
  and replaces the 200k prompt. A prompt sent more than 55 minutes after the
  last reply gets neither: Claude Code can compact an idle session on that prompt,
  after the hook has read the old size. On `PreCompact` it prints instructions that
  Claude Code appends to the summary prompt: keep the memory doc's link and
  every open labelled item, since Claude gets no turn before compaction.
  After compaction it names the
  doc to read first, found in the full transcript because the compaction
  summary can drop the link. It exits silently in run sessions (first prompt
  matching run-guard's role prefixes), so a stalled run points at the CLAUDE.md
  hold rather than this hook. Tests: `python3 -m pytest claude/hooks`.
  How compaction works and where hooks fit: `research/compaction.md`.
- Cloud commits are signed with an Anthropic SSH key not registered to this
  account, so they show as **Unverified** on GitHub. Dropping the
  `SessionStart` hook trades the identity back for a verified badge.

## Failure reporting in cloud

`cloud-setup.sh` writes a failure notice into `~/.claude/CLAUDE.md` before
downloading (overwritten on success), and best-effort steps append to
`~/.cloud-setup-errors.log`. The `SessionStart` hook
`hooks/cloud-setup-errors.sh` (matcher `startup`) prints that log on both the
`systemMessage` and `additionalContext` channels, and prints nothing when the
log is missing or empty.
