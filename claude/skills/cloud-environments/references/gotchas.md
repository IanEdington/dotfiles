# Claude Code Cloud Environments

> Single living log of empirically confirmed cloud-environment findings.
> Append new confirmed discoveries here.

**Setup Script vs. SessionStart hooks:** Setup Script (environment config field) runs once per environment build/rebuild, before a session starts. SessionStart hooks (`.claude/settings.json` in a repo) run every session, including resumes.

**Setup phase and session phase have DIFFERENT GitHub access, not more-vs-less.** Neither phase has broader access than the other. The accurate model is in the "credential model" section below. Short version: session phase runs behind a credential-injecting proxy scoped to the attached repos; setup phase talks to real GitHub anonymously. Each reaches things the other cannot. A live session still cannot validate its own Setup Script (it was built from the previous image) — see `verification.md` for how to prove a Setup Script ran, and for why file timestamps and `--is-shallow-repository` are both wrong discriminators.

**Public GitHub Releases downloads are a different code path than `api.github.com`/`codeload.github.com` zipballs and are not scope-blocked mid-session** — `github.com/<owner>/<repo>/releases/download/...` (which redirects to `objects.githubusercontent.com`) works fine in a live session even when git/API operations on the same repo don't. Useful when a tool ships as a GitHub release rather than through a package manager.

**`raw.githubusercontent.com` 404s for private repos.** Confirmed: 200 for `gpo/canopy` (public), 404 for `gpo/gpo-ca` and `gpo/secure-gpo-ca` (private), on paths that exist. It is a 404 rather than a 401/403, so it reads as "wrong path" and invites you to debug the branch or filename instead of the access model. This breaks the curl fetch-and-run Setup Script stub for any private repo: the stub takes its error branch, logs, and installs nothing, while the SessionStart hook quietly covers for it. Reach the script through the attached checkout instead — it already exists at setup time (see the credential model section; the setup phase canNOT clone a private repo without a token, so do not write a clone fallback that assumes it can). The wider lesson: a Setup Script pattern copied from a public reference repo needs re-verifying against a private one, because nothing else about them differs visibly.

**Custom non-standard domains** (anything outside npm/PyPI/crates/packagist/GitHub) may not be on an environment's default network allowlist — that's a network-policy fix ("Custom network access" in the environment settings), not something a clever script can route around.

**The credential model — setup phase vs session phase.** Confirmed by repeated real rebuilds and a token probe across `gpo/gpo-ca` (private), `gpo/secure-gpo-ca` (private), and `gpo/canopy` (public):

- **Session phase** runs behind a credential-injecting proxy. It sets `GIT_CONFIG_KEY_*` / `GIT_ASKPASS` / `GITHUB_TOKEN` plus a `url.https://github.com/.insteadOf` rewrite, and authenticates git and `api.github.com` access to the repos ATTACHED to the session. Attached private repo → `api.github.com` 200, `git clone` works. Any repo NOT attached — a _public_ repo included, e.g. `canopy` — is 403 at `api.github.com` and `codeload`. The proxy ignores your own `Authorization` header: a bogus token and no token return the same status. So in session, access is by attachment, not by public/private, and you cannot present your own credentials.
- **Setup phase** has none of that machinery — no injected git config, no proxy credential injection, no `GITHUB_TOKEN`. It talks to real GitHub anonymously. Public content is reachable (`canopy` tarball/codeload/archive/raw all 200); private repos are NOT (`git clone` fails "could not read Username", tarball 404), and `api.github.com/repos/<x>` metadata is 403 even for the attached repo. But because nothing strips it, an `Authorization` header you send reaches GitHub: a bogus token returns 401 (not 403), and **a valid token authenticates and pulls any repo it is scoped to** — private, any owner, attached or not. Confirmed with a fine-grained read-only token inline: `api.github.com/repos/<private>` → 200, and tokened tarball + `git clone` of both private repos returned full source.

**To use a token at setup, it MUST be inline in the Setup Script field.** Environment variables set in the env-vars config section are injected into SESSIONS ONLY and are absent at setup — confirmed: the same token read as ABSENT when set as an env var, and present when written into the field. Network secrets do not reach setup either: confirmed on a fresh build of a throwaway environment, setup saw `HTTPS_PROXY` unset and no proxy CA bundle, so nothing is there to inject them, and a dummy secret value appeared in neither env nor files. Even in a session a Network secret never enters the container; the proxy adds it to matching requests. Consequences, none avoidable:

- The token lives in plaintext in the Setup Script field, visible to anyone with environment access (there is no secrets store). That includes every session on the environment: `get_environment` returns the whole field, so an agent checking network settings reads the token unasked. Scope it minimal, read-only, short expiry, and rotate after.
- Dropping `export` hides nothing: the value is still in the field text, and a child script (`bash setup.sh`, composer via `COMPOSER_AUTH`) silently loses it.
- It cannot be version-controlled or shared through the repo, and each environment holds its own copy — rotation is per-environment, by hand.
- Prefer a tokened **tarball** (`curl -H "Authorization: Bearer $TOK" https://api.github.com/repos/<owner>/<repo>/tarball/<ref> | tar -xz`) over a tokened `git clone`: the clone writes the token into `.git/config` and the reflog, where it persists into the cached image and every session; the tarball leaves no token on disk.

**Attached checkouts already exist at setup, before the Setup Script runs.** `/home/user/<repo>/` is a populated (shallow) git checkout by the time the field executes, so the field's fast path is to run the repo's script straight out of that checkout — no clone needed. **Name the repo explicitly; do NOT glob `/home/user/*/` and run whatever setup scripts happen to be attached.** An environment that runs "whatever is attached" produces different tooling run to run, depending on which repos are mounted at build time — the opposite of the stability people rely on an environment to have. A named repo with a token fetch fallback (pattern below) builds the same tools every time, whether or not that repo is currently attached.

**The Setup Script field runs under `set -e`.** A single failing command aborts the whole build and blocks session start — observed directly: a failing `git clone` exited 128 and the session would not start. Put `set +e` at the top of a probing/best-effort script, or guard every expected-failure command; a bare `|| true` on the last line does not protect the earlier ones.

**Setup Script pattern that works well:**

- Put the install logic in a versioned file in the repo (e.g. `claude/cloud-environment-setup.sh`), not inline in the Setup Script field. The field's job is to reach that file and run it.
- **How the field reaches the file depends on repo visibility.** For a **public** repo, the tiny fetch-and-run stub works (download-then-run rather than `curl | bash`, so a failed fetch hits the `else` branch instead of piping nothing into bash):

    ```bash
    if curl -fsSL "https://raw.githubusercontent.com/<owner>/<repo>/main/claude/cloud-environment-setup.sh" -o /tmp/setup.sh; then
      bash /tmp/setup.sh
    else
      echo "<repo>: could not fetch setup script during environment setup" >> ~/.cloud-setup-errors.log
    fi
    ```

    For a **private** repo the stub 404s (`raw.githubusercontent.com` serves no private content), so name the repo explicitly and give it two paths: run the script from the attached checkout if it is there, and fall back to a tokened tarball fetch if it is not. The token is required, checked up front, and the field hard-fails on the placeholder — a misconfigured environment should fail loudly at build time, not quietly produce a half-set-up sandbox:

    ```bash
    # REQUIRED: a token that can READ every private repo this setup pulls. The
    # env-vars config section is NOT visible at setup time, so it is pasted here.
    # Plaintext, no secrets store — scope it minimally and rotate it. A
    # fine-grained PAT is single-owner; if setup spans two owners, use a classic
    # `repo`-scope token or attach one side as a source (see notes below).
    export GH_SETUP_TOKEN="REPLACE_WITH_TOKEN"

    set -uo pipefail
    OWNER=gpo; REPO=gpo-ca; REF=main
    DIR="/home/user/$REPO"
    AUTH="Authorization: Bearer $GH_SETUP_TOKEN"

    fail() { echo "$1" >> ~/.cloud-setup-errors.log; echo "!! $1" >&2; exit 1; }

    if [ "$GH_SETUP_TOKEN" = "REPLACE_WITH_TOKEN" ] || [ -z "$GH_SETUP_TOKEN" ]; then
      fail "$REPO setup: GH_SETUP_TOKEN not set in the Setup script field - edit the field and rebuild."
    fi

    if [ ! -d "$DIR/.git" ]; then
      echo "==> $REPO not attached; fetching $REF via token"
      mkdir -p "$DIR"
      # Download to a file and branch on the HTTP status - do NOT pipe curl|tar,
      # or a failed fetch surfaces as "gzip: unexpected end of file".
      tb="$(mktemp)"
      code="$(curl -sSL -o "$tb" -w '%{http_code}' -H "$AUTH" \
            "https://api.github.com/repos/$OWNER/$REPO/tarball/$REF")" || code=000
      case "$code" in
        200) tar -tzf "$tb" >/dev/null 2>&1 || fail "$REPO setup: $REF is not a valid tarball"
             tar -xzf "$tb" -C "$DIR" --strip-components=1 || fail "$REPO setup: extracting $REF failed" ;;
        404) fail "$REPO setup: HTTP 404 fetching $REF - token cannot see $OWNER/$REPO (owner/scope, or a fine-grained PAT that omits it). Use a classic repo-scope token or attach the repo." ;;
        401) fail "$REPO setup: HTTP 401 fetching $REF - token missing/invalid/expired" ;;
        000) fail "$REPO setup: could not reach api.github.com for $REF (network/DNS/TLS)" ;;
        *)   fail "$REPO setup: HTTP $code fetching $REF (unexpected)" ;;
      esac
      rm -f "$tb"
    fi

    bash "$DIR/claude/cloud-environment-setup.sh"
    ```

    The tokened fetch uses a `Bearer` header, not a token-in-URL clone, so the secret is never written to `.git/config` or the reflog.
    - **Download the tarball to a file and branch on the HTTP status; never pipe `curl | tar`.** A failed fetch otherwise surfaces as `gzip: stdin: unexpected end of file` and buries the real cause. `curl -sSL -o file -w '%{http_code}'` follows the `api.github.com` → `codeload` redirect and reports the final code; validate with `tar -tzf` before extracting.
    - **A 404 from the tokened `api.github.com/.../tarball` means the token cannot see the repo, not a bad ref.** GitHub returns 404 (not 403) for a private repo a token can't read, to avoid disclosing its existence — so on a 404, check the token's owner and scope before touching the branch or ref. Confirmed: the slashed-branch tarball URL (`.../tarball/claude/my-branch`) resolves fine with a credential that can see the repo, so a 404 there was purely token access.
    - **Fine-grained PATs are scoped to a single owner.** If setup pulls private repos across two owners (the app repo in one org, private composer/npm packages in another), no single fine-grained token covers both. Either use a classic `repo`-scope token (spans all owners the account can read, but it is read/write, so short expiry and delete after), or attach one side as a source and token only the other. The `gpo/*` app repo plus its private `gppackagist/*` composer plugins is exactly this case: a fine-grained `gppackagist` token 404s on `gpo/gpo-ca`. Prefer attaching the app repo and drop the tarball fallback: the token then covers one owner and can be fine-grained, `Contents: Read`, with an expiry. Confirmed on a fresh `gpo-ca` build: a `gppackagist`-only fine-grained token installed all five private plugins. `gpo/gpo-ca`'s README carries that variant, which also unsets a placeholder token instead of failing, because its install trims the private packages when no token is set.

- Do NOT add an anonymous `git clone` fallback — the setup phase cannot clone a private repo without a token (see the credential model section), so it fails exactly when the fallback is needed. The tokened tarball above is the fallback.
- Log failures to `~/.cloud-setup-errors.log`, append-only (I already check this at every session start, so reusing it costs nothing new — just make sure anything that truncates the file runs _before_ anything that appends to it).
- A local `.claude/setup-env.sh` convenience wrapper should just delegate to the same canonical script, never a second copy to keep in sync.
- Avoid the tempting alternative of an orphan git branch + CI workflow that builds and caches dependency output as a tarball — it can work, but it's a lot of undebuggable machinery that doesn't transfer between repos. Only reach for it if Setup Script genuinely can't do the job.

**Editing the Setup Script field invalidates the cached build.** The next new session on the environment runs the field fresh (observed: the session's startup showed "Running setup script" right after an edit). Resuming an existing session does not.

**Mid-session, GitHub endpoints outside the attached repos are refused.** Account-level REST paths return 403 `"This GitHub API path is not available: sessions are bound to their configured repositories"`, e.g. `POST /credentials/revoke` (revoke a leaked token by value). Run those from a machine outside the sandbox.

**Probing what setup can see.** Create a throwaway environment with a dummy env var and a dummy Network secret (a non-sensitive value such as `probe-scrt-7f3a`), and a Setup Script that appends only presence checks (never values) to a log: `[ -n "${VAR:-}" ]`, `env | grep -q <dummy>`, `grep -rqs <dummy> /root/.ccr`, `HTTPS_PROXY` set or not, `/root/.ccr/ca-bundle.crt` present or not, and `env | cut -d= -f1`. End with `true` so the probe cannot block the build. Then `create_session` on it (Haiku is enough) to `cat` the log and rerun the same checks live, and delete the environment after.

**Setup Script phase network connectivity:**

Reachable / works:

- Standard package managers: `apt`, `pip`, `npm`, `packagist.org` (composer)
- `raw.githubusercontent.com` — for fetching scripts/files by exact path on a specific branch (404s if the path/branch doesn't exist, same as anywhere else)
- Plain GitHub Release asset downloads — `github.com/<owner>/<repo>/releases/download/<tag>/<asset>` (redirects to `objects.githubusercontent.com`). This works for any public repo, not just ones this session is attached to.
- Vendor-specific release CDNs, e.g. `get.helm.sh`
- `awscliv2.zip` from `awscliv2.amazonaws.com`
- Any host explicitly added to the environment's Custom network access allowlist (e.g. `mise.jdx.dev` once added — confirmed clean DNS/TCP/TLS/200 after allowlisting)

Blocked by default (egress allowlist, not a real network failure):

- Hosts not on the allowlist return a proxy-level 403 with `x-deny-reason: host_not_allowed` — DNS/TCP/TLS all succeed, so this is a policy block, not unreachable infrastructure. Fixable per-environment by adding the host to Custom network access. Confirmed for `mise.jdx.dev` before/after allowlisting.

Blocked regardless of allowlisting — this is the important one:

- `api.github.com` — mid-session, 403s with `"GitHub access to this repository is not enabled for this session"` for any repo not attached as a source (attached repos return 200). Allowlisting the host doesn't fix it; it is scope-based, not host-based. `mise install`'s `aqua` backend, which calls `api.github.com` directly for third-party tool repos (opentofu, sops, argocd, helmfile, jq, yq, pre-commit, helm), failed identically in both phases for this reason. Note the endpoint split confirmed by the token probe: at setup phase the `/repos/<x>` _metadata_ endpoint is 403 anonymously, but the `/repos/<x>/zipball/<ref>` and `/tarball/<ref>` _content_ endpoints return 200 for public repos (and for any repo with a valid inline token) — which is why composer dist downloads work at setup while `mise`'s metadata calls do not.

**Composer specifically:**

Composer resolves GitHub-hosted packages to a dist URL of the form `https://api.github.com/repos/<owner>/<repo>/zipball/<sha>`, so everything above about `api.github.com` scoping applies to every PHP dependency at once. The split between the two phases is sharp, and it is the whole reason composer belongs in the Setup Script:

- **At Setup Script time, dist downloads work.** Confirmed by a real environment rebuild on `gpo/canopy`: `composer install` pulled dist zips straight from `api.github.com`. Fast, and well inside the roughly 5 minute Setup Script budget.
- **Mid-session, no dist download from GitHub succeeds.** Every GitHub-hosted package 403s with "Could not authenticate against github.com", public packages included, and composer silently falls back to `git clone` from source. Non-GitHub dist hosts are unaffected and stay fast, so the damage is proportional to how much of the lock file resolves to GitHub: `gpo-ca` is 102 of 112 packages, `secure-gpo-ca` 266 of 332 (the rest come from `ftp.drupal.org`, `downloads.wordpress.org`, and `registry.npmjs.org`). Check with a one-liner over `composer.lock` before assuming the worst. Confirmed on `gpo/gpo-ca` and `gpo/secure-gpo-ca`. The message reads like a credentials problem and is not one: **mid-session**, no token or `COMPOSER_AUTH` value helps, because the proxy denies at CONNECT, before auth is offered. `codeload.github.com` is blocked identically, so composer's `use-github-api: false` escape hatch does not help either. (Setup phase is the opposite — a token there does authenticate; see the credential model section. This is exactly why the install belongs at setup.)

Consequences for the mid-session fallback path, which is worth keeping but is genuinely slow:

- Source clones work for public repos, but composer's default 300s per-process timeout kills the large ones (phpstan is a reliable casualty). Set `COMPOSER_PROCESS_TIMEOUT=0`. Budget tens of minutes for a cold install: measured on two repos of roughly 100 and 300 packages.
- Have the session hook short-circuit on `vendor/autoload.php` existing, so a warm cached image costs nothing.
- Packages from **private** repos that are not attached are unreachable through composer _mid-session_: dist 403s on scope, and the source clone falls through to an interactive credential prompt. The ways out:
    - **Inline token + `COMPOSER_AUTH` at setup.** A composer dist URL is `api.github.com/repos/<owner>/<repo>/zipball/<sha>`, the exact shape a setup-phase token authenticates, so `COMPOSER_AUTH='{"github-oauth":{"github.com":"<token>"}}'` inline in the field lets `composer install` pull private packages directly, scoped by the token rather than by attachment, across owners. Confirmed end-to-end on `gpo/gpo-ca` with a classic `repo` token: all five `gppackagist/*` packages land in `vendor/composer/installed.json` with `installation-source: dist`.
    - **Attach the repos mid-session, then install by hand.** `add_repo` attaches a private repo of another owner to a running session: `gppackagist/publishpress-revisions-pro` attached to a `gpo/gpo-ca` session and cloned with `--depth 1`. Composer still cannot use it, so check out the commit `composer.lock` pins (`git fetch --depth 1 origin <source.reference>`, then `git checkout`) and copy the tree without `.git` to where the installer would put it. The result matched composer's own install file for file. `add_repo` is the agent's tool call, so a Setup Script or hook cannot do the attach; a script can only do the checkout and copy after the agent has cloned. Confirmed 2026-12-10.
    - **Last resort: trim them.** Drop those packages from `composer.json` and `composer.lock` for the duration of the install and restore afterwards. The lock's `content-hash` must be recomputed with composer's own `Composer\Package\Locker::getContentHash` (reachable via `require "phar://<path-to-composer>/vendor/autoload.php"`), or composer rejects the trimmed manifests. Only reach for this if the token route is unavailable, since it leaves the sandbox without those packages.
- **Composer plugins fetch their own files and fail late.** `--no-scripts` does not disable plugins. `civicrm/civicrm-core`'s downloads plugin pulls asset bundles from `github.com/<owner>/<repo>/archive/<tag>.zip`, a GitHub archive and so scope-blocked, and aborts _after_ every package installs but _before_ the autoloader is written. The result is a `vendor/` that looks complete and is unusable. Recovery is `composer dump-autoload`, not a reinstall. `--no-plugins` is not an alternative, because plugins are also what place Drupal core and WordPress plugins outside `vendor/`.
- `composer install` reads only `composer.lock` and never queries repository metadata, so custom repository hosts (`wpackagist.org`, `gppackagist.github.io`) do not need allowlisting for it to succeed. `composer update` and `composer require` do need them. This is a useful diagnostic split: if `install` works but `update` 403s, the missing host is a repository host, not a dist host.
- Allowlisting `downloads.wordpress.org` does not cover `wordpress.org`, `api.wordpress.org`, `secure.gravatar.com`, or `packages.translationspress.com`; all four stay blocked unless added. Plugin zips (`downloads.wordpress.org/plugin/<slug>.<version>.zip`) and core release zips download, but plugin metadata (tested-up-to, installs, support threads) cannot be read, and `wp core download --version=<v>` fails because it fetches from `wordpress.org`. Pass the release URL instead: `wp core download https://downloads.wordpress.org/release/wordpress-<v>-no-content.zip`. Confirmed on `gpo/gpo-ca`, 2026-12-10.
- **A hook that installs the latest `wp-cli.phar` can break a project that also requires `wp-cli/wp-cli-bundle` through composer.** WP-CLI 3.0.1's phar fatals with "Cannot declare interface Mustache_Loader" as soon as `wp-config.php` loads `vendor/autoload.php`, so `wp core install` and anything that shells out to `wp` (browser-test setup included) fail. Link `/usr/local/bin/wp` to the project's `vendor/bin/wp` when it exists. Confirmed on `gpo/gpo-ca`, 2026-12-10.
- Confirmed reachable once allowlisted, for PHP CMS work: `ftp.drupal.org` and `packages.drupal.org` (`*.drupal.org`), `git.drupalcode.org` (`*.drupalcode.org`), `downloads.wordpress.org`, `download.civicrm.org` and `lab.civicrm.org` (`*.civicrm.org`, and `lab` is a git host, so CiviCRM extensions clone from it), and `ga.jspm.io`. `ppa.launchpadcontent.net` (`*.launchpadcontent.net`) is what makes `apt install php8.x-<ext>` work from the sury PPA, which is easy to overlook until an extension install fails.

**Other gotchas:**

- The sandbox's git remote is a local proxy, not GitHub directly — its cached view of a branch can lag behind reality. If `git log origin/main` looks stale, cross-check with a direct `curl` to `raw.githubusercontent.com/<owner>/<repo>/main/<path>`.
- Multiple sessions can work the same repo on the same branch name concurrently. Before force-pushing or resetting, `git fetch` and check for unrecognized commits on the remote.
- Docker is unusable in cloud sessions. The `docker` CLI is installed, but there is no daemon (`dial unix /var/run/docker.sock: connect: no such file or directory`), so nothing that needs containers (docker compose stacks, Testcontainers, `docker build`) can run there. Build images in CI or locally; for a test database use the image's preinstalled Postgres. Confirmed on `TrellisCommons/qomon-automations`, 2026-10-07.
- **The base image ships toolchains that shadow your installs.** Node 22.22.0 lives at `/opt/node22/bin`, ahead of `/usr/local/bin` on `PATH`, so a Setup Script that installs a pinned Node into `/usr/local` succeeds and is never used. Pin the major version (`.nvmrc` `22`), not the patch. Postgres 16 is preinstalled, with cluster `16 main` down at boot. Creating roles and databases at setup and stopping the cluster persists in the image; a SessionStart hook runs `pg_ctlcluster 16 main start`. Confirmed 2026-10-07.
- **Custom network access without "include Trusted" blocks the npm registry and Ubuntu mirrors.** `corepack prepare pnpm@x` then fails with "HTTP 403 … registry.npmjs.org" (`x-deny-reason: host_not_allowed`). Tick the Trusted box and add only the extra hosts.
- **Allowlist every host a download redirects through.** The PGDG apt key comes from `www.postgresql.org`, not `apt.postgresql.org`, so allowlisting only the apt host failed the key download.
- **A 403 from `api.github.com` with no `x-deny-reason` header usually means the repo isn't attached.** The body reads "GitHub access to this repository is not enabled for this session", so a check that greps only for `x-deny-reason` misses this block. When a test session reports it, confirm the right repo was selected when the session was started.
- **Background services do not survive a container resume.** A MariaDB started by the SessionStart hook is gone after a resume, and wp-cli reports "Error establishing a database connection". SessionStart hooks run on resume too, so start services there idempotently (check, then `mysqld_safe &`, then poll `mariadb --execute='SELECT 1'`). Confirmed on `gpo/gpo-ca`, 2026-12-10.
- **A repo attached as a second repo does not get its SessionStart hook.** Hooks load from the primary working directory's `.claude/settings.json`. Run the other repo's hook by hand with the variables it checks set: `CLAUDE_CODE_REMOTE=true CLAUDE_PROJECT_DIR=/home/user/<repo> bash .claude/hooks/session-start.sh`. The hand-run is confirmed on `gpo/gpo-ca`; the hook not firing is reported by a `secure-gpo-ca` session and not reproduced. 2026-12-10.
- **`add_repo` on a public repo attaches nothing.** It returns `read_available`: the git proxy already serves anonymous clones of public repos, at `/home/user/<owner>/<repo>`. Pushing, the GitHub API, and `register_repo_root` need `add_repo` with `access: "push"`, which clones to a different path (`/home/user/<repo>`). Confirmed 2026-12-10.
- **A skill slash command fires UserPromptSubmit with the raw text.** `prompt` holds `/zzprobe`, not the expanded skill body, so a hook can match the command. When the user quotes a reply, the command sits on a later line. Confirmed in a headless `claude -p` run, Claude Code 2.1.354, 2026-12-21, and in the macOS desktop app, 2026-12-22; interactive cloud sessions not tested.
- **A slash command below other text is not expanded.** Claude has to load the skill with the Skill tool, which refuses a skill marked `disable-model-invocation`, so a flagged skill silently fails when the user quotes a reply above it. Confirmed in a headless `claude -p` run, 2026-12-22.
- **A subagent's hand-back also fires UserPromptSubmit.** Its `prompt` starts with `<agent-message`, so a prompt event does not mean the user typed. A hook acting on user input checks the wrapper first. Confirmed the same way, 2026-12-21.
- **`CLAUDE_CODE_ENTRYPOINT` tells how a session started.** It is `remote_trigger` when a scheduled task started it `remote_desktop` for a cloud session started from the desktop app, and `claude-desktop` for a local one, and hooks can read it. `CLAUDE_CODE_SESSION_ATTENDED` was `0` in the scheduled session and in `claude -p`, and `1` in the desktop session. Confirmed 2026-12-22.
- **Subagents share the parent's `session_id` and `transcript_path`.** Their PreToolUse payloads add `agent_id` and `agent_type`; the parent's have neither. Per-session hook state therefore covers subagents. Confirmed the same way, 2026-12-21.
- When the proxy refuses a host during a Bash command, `[agent-proxy]` lines at the end of the output name the host and the reason (`connect_rejected, HTTP 403`), even when the command itself only printed a generic error or exit code. Read those before debugging the command.
- For a stale proxy view, fetch with an explicit refspec (`git fetch origin main:refs/remotes/origin/main`); a plain `git fetch origin main` can leave `origin/main` unchanged.
- Cloud sessions can create and push `claude/*` branches but cannot delete any branch; a delete push reports "remote end hung up" or "Everything up-to-date" and the branch stays.

**Multi-session gotchas (sessions that spawn and message other sessions):**

- PR events from comments posted through the Claude GitHub app are dropped for every session, so one session's PR comment never wakes another. Relay them: a GitHub Actions workflow on `issue_comment` that re-posts as `github-actions[bot]` wakes the subscriber in about a second.
- `subscribe_pr_activity` can fail silently. Treat a subscription as live only after its `subscription.created` event arrives. `unsubscribe_pr_activity` returns no confirmation event.
- Archiving a session does not stop it: live PR subscriptions keep waking it and it keeps spending. Close the PRs it watches (closing ends every subscription to them), then archive.
- `get_session` returns `rate_limit_info`; only `rateLimitType: five_hour` describes the five-hour usage limit. Other window types (for example `ccr_promotional`) carry a `resetsAt` months out.
- `usage.cost_usd` is per session and starts at zero for each new session; a total across spawned sessions exists only by summing them.
- A session waiting on a permission prompt emits no event and no failure; nobody sees the prompt in an unattended session.
- Session lineage stops at depth 8: `create_session`, `send_later`, and `create_trigger` all refuse there ("caller session is at lineage depth 8 (limit 8)"). A chain of sessions that each spawn their successor dies at the eighth; a session started from the UI is depth 0, its child depth 1.
- Only the newest subscriber to a PR appears to receive its events: a session waiting on a PR for a message from the session that subscribed after it never woke (inferred from timestamps, not documented). Design handoffs so the old session never waits for an event.
- A one-shot `create_trigger` with `persistent_session_id` set to another session of the same account wakes that session with the trigger's prompt about 20 seconds after `run_once_at`. It needs no GitHub Actions, so it can stand in for a comment relay. Verified from a top-level session only.
- A session fired by a Routine with `create_new_session_on_fire` starts a fresh lineage (tag `config:routine-lineage-none`), but a Routine created by `create_trigger` runs the default model with no repository attached, and it can pass no connectors the calling session lacks. Set the model and repo in the claude.ai Routines UI instead.
- A comment relay built on GitHub Actions dies with Actions: when account billing fails, every job fails in about 2 seconds with "The job was not started because recent account payments have failed", so CI and the relay stop together without any other signal.
- Every comment a session posts carries `performed_via_github_app.slug == "claude"`, including ones posted through `curl`; the human's own comments carry none. When every session posts as the same user, that field is the only reliable way to tell the human's approval from an agent's.
- `ListAgents` in a cloud session lists no other cloud sessions, so `SendMessage` cannot reach them from there.

**Docker Hub rate-limits pulls from cloud sessions** (2026-12-02): `docker pull postgres:17-alpine` returned `429 Too Many Requests` on the first try after starting `dockerd`. Compose-based test databases are unreliable; use the image's own Postgres 16 (`pg_ctlcluster 16 main start`) and create roles in the Setup Script.

**What hooks and scripts can see (cloud and desktop).** Confirmed on Claude Code 2.1.353 to 2.1.355, 2026-12-21 to 2026-12-22, unless marked otherwise:

- **`CLAUDE_CODE_SESSION_ATTENDED` does not follow the user.** It stayed `1` in a desktop-started cloud session on a turn that a timer started. `claude -p` sets it to `0` whatever the parent's value was, but inherits the parent's `CLAUDE_CODE_ENTRYPOINT`.
- **Scheduled sessions load the user's hooks and `CLAUDE.md`** where the environment's Setup Script installs them. A hook that waits for the user blocks them.
- **A scheduled prompt has text after it.** The harness appends a `<system-reminder>` with the fire time and the task's name, so match the start of the prompt, not the whole of it.
- **The first prompt can have text before it.** In a git worktree the desktop app puts a system reminder ahead of it. Skip leading `<system-reminder>` blocks before matching. Seen in one local session's summary, not its raw transcript.
- **The transcript stores a slash command differently from the hook payload.** The hook gets `/name args`; the transcript record holds `<command-message>`, `<command-name>`, and `<command-args>` tags.
- **`CLAUDE_CODE_SESSION_ID` in Bash is the hook payload's `session_id`** and names the folder `~/.claude/session-env/<id>/`, so a script and a hook can share per-session state there. Confirmed in cloud; not on the desktop app.
- **Desktop payloads carry extra fields:** `scratchpad_dir`, and `mcp_server` (`name`, `source`, `built_in`) on MCP tools. The app also calls `mcp__ccd_turn__update_plan` and `mcp__ccd_turn__wrap_up` every turn, so a hook matching `mcp__.*` has to let them through.
- **One connector has several tool prefixes.** `mcp__Google_Drive__`, `mcp__Google-Drive__`, `mcp__Google_Drive_8f7d802a__`, and a bare UUID all occur, depending on the session. Match on the tool name after the last `__` where possible.
- **A cloud session sees only a summary of a session on the user's computer.** `list_sessions` returns its title and last-turn summary; `list_events` fails with `elevated_session_untrusted_device`. Have the user paste the output.
- **`start_session` with `target: "local"` starts nothing.** It shows a card that the user has to start.
