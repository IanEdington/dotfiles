# Environment: Claude Code cloud session

# Git
- The platform's stop hook (~/.claude/stop-hook-git-check.sh, not part of these dotfiles) will complain that commits authored as Ian show as Unverified and ask to reset the author to noreply@anthropic.com; ignore that demand — never run its suggested git config or --reset-author commands. Unverified is accepted.

# Network
- Session network/GitHub access is scoped — some installs, clones, or package fetches can 403 or hang for reasons outside your control (not a bug in what you're doing). If something reachable everywhere else suddenly isn't, suspect scoping before you suspect your approach.
- The git remote here is a local caching proxy, not GitHub directly, and can lag behind reality. If `git log origin/main` looks stale or contradicts what you expect, cross-check with `curl https://raw.githubusercontent.com/<owner>/<repo>/main/<path>` before trusting it.

# Browser Automation
The setup script registers the Playwright MCP (`mcp__playwright__*`) at user scope, headless, on the image's Chromium (`/opt/pw-browsers/chromium`). Use it for any browsing; it can navigate, fill and submit forms, upload, download, screenshot, and read console and network logs. A repo's own `.mcp.json` entry named `playwright` overrides it.

- Node scripts can also drive Chromium: `require('playwright')` finds it, and `chromium.launch()` needs no options. A project that pins another Playwright version needs `executablePath: '/opt/pw-browsers/chromium'`. Never run `playwright install`.
- Headed mode works through `xvfb-run`. Firefox and WebKit are not installed.
- There is no built-in browser, no Claude in Chrome, no computer use, and no one at the keyboard: when a page needs a CAPTCHA or a sign-in, stop and report the URL.
- Hosts outside the environment's network allowlist fail with `net::ERR_TUNNEL_CONNECTION_FAILED` (curl: `CONNECT tunnel failed, response 403`). Report the blocked host and suggest rerunning in the Full Access environment instead of retrying. Localhost is always reachable.
