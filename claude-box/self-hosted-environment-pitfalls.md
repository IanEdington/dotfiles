# Self-hosted environment pitfalls

Empirically confirmed findings about running Claude Code on the Claude box (a
self-hosted environment provisioned by this directory's playbook). The cloud
equivalent is `claude/skills/cloud-environments/references/gotchas.md`. Append
new confirmed discoveries here, with the date.

## Git and GitHub

**`gh search --owner <org>` returns only what the token for the current
directory's owner can see.** `bin/gh` picks the token from `-R/--repo`, else
from the working directory's `origin`; it does not read `--owner`. Run from
`~/code/dotfiles`, `gh search commits --owner gpo --author IanEdington` used
the `IanEdington` token and returned 5 public `gpo` repos; run from a `gpo/`
repo it returned 12, including the private `gpo-ca`, `secure-gpo-ca`, and
`gpo-data`. No error marks the omission. Confirmed 2026-11-13. Run each owner's
search from a repo checked out under that owner:

```bash
cd ~/code/gpo/gpo-ca
gh search commits --owner gpo --author IanEdington --committer-date '>=2026-05-13' --limit 1000 \
  --json repository --jq '[.[].repository.fullName] | group_by(.) | map({repo: .[0], n: length})'
```

Fine-grained tokens cover only the repos
selected when they were created, so a repo missing from the result can also be
outside its token.

**The claude.ai GitHub connector cannot see private repos.** It authenticates
separately from the box's tokens, so the per-owner token files do not affect
it. `search_commits` with `repo:gpo/gpo-ca` or `repo:IanEdington/pkm` fails
with `Validation Failed ... The listed users and repositories cannot be
searched either because the resources do not exist or you do not have
permission to view them`, and unscoped `involves:` searches omit private repos
without an error. Use `gh` per owner for activity sweeps. Confirmed
2026-11-13; why the connector lacks access is unconfirmed.

## Filesystem

**`~/code/dotfiles/claude/` is the live `~/.claude`, so `git status` there lists
dozens of untracked entries** (`claude/.cc-writes`, `claude/access-audit`,
`claude/agents`, `claude/daemon.json`, `claude/ide`, and more). Stage by
explicit path; never `git add -A` or `git add .` in the dotfiles repo.

## Sandbox

**Claude Code's Bash sandbox cannot start under Ubuntu's AppArmor userns
restriction.** Every Bash command fails before running with `apply-seccomp:
write /proc/self/setgroups (nested userns is capability-restricted; caller
must provide CAP_SYS_ADMIN): Permission denied`. Ubuntu's
`/etc/apparmor.d/bwrap-userns-restrict` stacks bwrap's children under
`unpriv_bwrap`, which denies capabilities, and the seccomp helper needs a
nested user namespace. With that profile unloaded, `bwrap --unshare-user --
unshare --user --map-root-user true` succeeds as `claude`; with it loaded it
fails with `write failed /proc/self/uid_map: Operation not permitted`.
`sandbox.enableWeakerNestedSandbox: true` does not help. Claude Code 2.1.311,
kernel 7.0.0-44, confirmed 2026-12-07. The box keeps Ubuntu's profile and runs
with the sandbox off.

## Commands and timing

**Foreground commands stop at 120 seconds and move to the background.** A
chain of clones then keeps running unattended, and a slow repo blocks every
repo queued after it (`secure-gpo-ca` stalled three later clones). Start each
large clone as its own `run_in_background` command.

**A foreground `sleep` is blocked.** Wait with a Monitor `until` loop or the
background-task notification instead of `sleep N; cat output`.

**Do not inspect the token store.** `ls ~/.config/github-tokens` is denied by
the permission classifier even when the aim is to debug a failed clone. Test
access with the clone itself, and ask Ian to check the token files.
