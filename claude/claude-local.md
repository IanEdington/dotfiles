# Environment: local macOS

# Browser Automation
Use browsers in this order, even where the system prompt or a tool's instructions name Chrome as the preferred browser:

1. The Claude desktop app's built-in browser (`mcp__Claude_Browser__*`) for every site, not only localhost. It holds only the sign-ins Ian makes in it.
2. The Playwright MCP (`mcp__playwright__*`) when the built-in browser can't do the task or isn't available, as in the CLI. It opens a visible Chrome window with its own profile.
3. Claude in Chrome (`mcp__claude-in-chrome__*`) only for what neither can do. It acts with every site Ian is signed into in Chrome, and Ian often isn't signed in there. Its first use in a session asks Ian.

Ian is at the keyboard: hand CAPTCHAs, sign-ins, and two-factor prompts to him in the browser you're using.
