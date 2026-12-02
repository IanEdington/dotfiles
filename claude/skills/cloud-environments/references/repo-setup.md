# Setting up an environment for a repo (run)

The end-to-end path when the user asks to set up a cloud environment for the
repo in this session. Save nothing without the user's yes in chat on the
proposal (network, variables, secrets, setup script). The
`create_environment` and `update_environment` approval cards are not enough
on their own: the user reads the proposal, not the card.

## 1. Read the repo and the current environment

- `package.json` (or equivalent) scripts, lockfile, runtime pins (`.nvmrc`,
  `engines`), `.env.example`, compose files, and the CI workflow. CI is the
  spec for what tests need: services, env vars, versions.
- `mcp__claude-code-remote__get_environment` with no id. Copy the Default
  environment's setup script: it carries the user's dotfiles stub, which every
  new environment's script starts with, unchanged.
- Repo-specific setup never goes on Default; create a personal environment
  named after the repo.

## 2. Write the script and run it here

- Script starts in the folder holding the checkouts: guard with
  `if [ -d <repo> ]; then cd <repo>; ...; fi`, `set +e`, log failures to
  `~/.cloud-setup-errors.log`, `exit 0`.
- Install with the frozen lockfile, then the build step that tests depend on
  (codegen such as `prisma generate` included).
- Services: prefer what the image ships (`pg_ctlcluster 16 main start`,
  `psql`) over Docker. Docker Hub returns `429 Too Many Requests` from cloud
  sessions, so compose-based test databases fail at random. Create roles and
  databases in the script, then stop the service: processes are not cached.
- Run the whole script from the parent folder here, then the repo's test
  command (`pnpm check` or the CI equivalent), and see it pass. Note the
  version gap if the image's service differs from CI's.

## 3. Propose, tersely

One short list: network, variables, secrets, risks, gaps. The user scans it;
lead with the decision.

| Field | Rule |
|---|---|
| Network | Limited, package registries on. Add only hosts the build provably fetches (e.g. `binaries.prisma.sh` for Prisma 6 engines). GitHub hosts, `raw.githubusercontent.com` included, are reachable without listing them; the dotfiles stub works with no extra host. |
| Variables | Only ones a test or build fails without. Cite the line that requires it (e.g. `global-setup.ts:9` throws without `DATABASE_URL`), and point it at the native service's port, not the compose port. |
| Secrets | Usually none: name what tests mock. Real keys go through `request_credential`, never variables. |

After the user's yes, call `create_environment` with `repositories` set and
`switch_session: "network_only"`.

## 4. SessionStart hook for services

Offer a repo hook that starts the service in cloud sessions only:

```bash
#!/bin/bash
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
command -v pg_ctlcluster >/dev/null || exit 0
pg_ctlcluster 16 main start 2>/dev/null || true
exit 0
```

Wire it in the repo's `.claude/settings.json` under `SessionStart`, test it by
stopping the service and running it, then commit and open a PR.

## 5. Document it in the repo

Add the environment to the repo's existing run docs. If the user named a
file (often the README) and the commands live elsewhere, say where and ask
before writing; link from the README either way. Cover: network, variables, secrets,
the repo part of the setup script, and why native services instead of Docker.
Leave out the dotfiles stub and anything personal; many repos are public.
Expect the doc and the saved environment to drift; say so in the PR.

## 6. Verify from a fresh session, and report

Spawn with `mcp__claude-code-remote__create_session`: the new
`environment_id`, `source_url`, and `source_revision` set to the branch that
has the hook if it is not merged yet. Its prompt: report raw output, edit
nothing, answer follow-up questions sent by the session that started it, and
check:

1. Dotfiles fetched: `~/.claude/CLAUDE.md` does not say "could not be fetched".
2. `~/.cloud-setup-errors.log`, and that `node_modules` and build output exist
   before anything is installed.
3. Service already online (the hook ran), variable set, `select 1` works.
   Strip Prisma's `?schema=` before passing a URL to `psql`; libpq rejects it.
4. Each allowlisted host returns non-403, with any `x-deny-reason`.
5. A smoke run passes with no manual install or build: one fast unit test
   file plus one database-backed test file (e.g. `pnpm --filter <api>
   exec vitest run <one db test>`), not the whole suite. The full suite runs
   uncached here (gpo-monolith's `pnpm check`: 7.5 minutes) and proves
   nothing more about the environment; Step 2 already ran it once.

Schedule `send_later` (about 5 minutes) to read its result with
`list_events`, then report pass or fail per check to the user.

## Git hygiene during this work

Before every push to the work branch, check its PR:
`gh api repos/<owner>/<repo>/pulls/<n> --jq .merged`. The user may merge the
hook PR mid-session; a later docs commit then goes on a branch restarted from
`origin/main`, in a new PR. Never edit a merged PR's title or body.

Done when: the environment exists, the fresh session's smoke run passed
without manual steps, the hook and docs PRs are open, and the user has the
per-check report.
