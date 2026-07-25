---
name: cmux-browser
description: >
  Browser automation using `cmux browser` CLI (WKWebView-based headless browser with a Playwright-style command surface).
  MUST activate when user mentions ANY of: "cmux", "cmux browser", "cmux 브라우저",
  "cmux로 열어", "cmux로 해줘", "cmux browser로", "cmux 활용", "cmux browser skill".
  Covers ALL browser tasks: page reading, data extraction, form filling, screenshots,
  web scraping, login automation, and interactive testing.
  Supports parallel browsing via background sub-agents — each agent gets its own
  independent surface. Use for multi-site research ("여러 사이트 조사", "병렬로 조사").
  CRITICAL: When this skill is activated, ALL web interactions MUST use `cmux browser`
  commands via Bash tool. NEVER fall back to WebFetch, WebSearch, or Chrome MCP tools.
---

# cmux browser

## Mandatory Behavior

When this skill is activated:
- **MUST** use `cmux browser` commands via Bash tool for ALL web interactions
- **MUST NOT** use WebFetch, WebSearch, or any `mcp__claude-in-chrome__*` tools as substitutes
- If cmux browser fails after 3 attempts, report the error to the user instead of silently switching tools
- Sub-agents **CAN and SHOULD** use cmux browser — see Parallel Browsing section

## Surface Model

Every session starts with `open`, which returns a surface ID. Use it in all subsequent commands.

```bash
cmux browser open https://example.com    # → OK surface=surface:7
cmux browser surface:7 <subcommand> [args] [flags]
```

## Core Workflow

```
open → wait → snapshot/extract → interact → verify
```

Note: `close` subcommand is NOT supported. Surfaces are cleaned up automatically.

## Task Recipes

### Recipe 1: Read & Summarize a Web Page

```bash
# 1. Open — macOS-safe surface parse (BSD grep has no -P / \K)
SURFACE=$(cmux browser open https://example.com 2>&1 | grep -oE 'surface:[0-9]+' | head -1)

# 2. Wait for load (prefer --selector/--text when a specific element is needed)
cmux browser $SURFACE wait --load-state complete --timeout-ms 15000

# 3. Extract text — PREFER get text / get html over eval (see Known Limitations)
cmux browser $SURFACE get text "body"
cmux browser $SURFACE get text "main"      # or "article"
cmux browser $SURFACE get html "body"      # NOTE: get html REQUIRES a selector
```

For long pages, scroll and re-extract:
```bash
cmux browser $SURFACE get text "body"
cmux browser $SURFACE scroll --dy 2000
cmux browser $SURFACE get text "body"
```

### Recipe 2: Extract Structured Data

Prefer DOM-access commands — they work even where `eval` is blocked (see Known Limitations).
```bash
cmux browser $SURFACE get attr "a.primary" --attr href
cmux browser $SURFACE get count ".list-item"     # may js_error on CSP sites → fall back to get html + parse
cmux browser $SURFACE get html "body"            # then parse with shell/python (grep, jq, BeautifulSoup)

# eval works on MOST sites, but FAILS with js_error on CSP-strict sites (e.g. Hacker News):
cmux browser $SURFACE eval "JSON.stringify(Array.from(document.querySelectorAll('h2')).map(h => h.textContent))"
```

**Robust fallback** (replaces eval-based extraction entirely):
```bash
cmux browser $SURFACE get html "body" | python3 -c "import sys,re; ..."   # parse outside the browser
```

### Recipe 3: Form Filling & Submission

```bash
cmux browser $SURFACE fill "#email" --text "user@example.com"
cmux browser $SURFACE fill "#password" --text "$PASSWORD"
cmux browser $SURFACE select "#country" --value "KR"
cmux browser $SURFACE check "#agree-terms"
cmux browser $SURFACE click "button[type='submit']" --snapshot-after
cmux browser $SURFACE wait --text "Welcome" --timeout-ms 10000
```

### Recipe 4: Multi-page Navigation

```bash
cmux browser $SURFACE goto https://example.com/page2 --snapshot-after
cmux browser $SURFACE wait --load-state complete --timeout-ms 10000
cmux browser $SURFACE click "a.next-page" --snapshot-after
cmux browser $SURFACE back
```

### Recipe 5: Screenshot & Visual Debugging

```bash
cmux browser $SURFACE screenshot --out /tmp/page.png
cmux browser $SURFACE highlight ".target-element"
cmux browser $SURFACE snapshot --interactive --compact
```

## Quick Reference

| Task | Command |
|------|---------|
| Open URL | `cmux browser open <url>` |
| Wait for load | `wait --load-state complete --timeout-ms 15000` |
| Wait for element (more reliable) | `wait --selector "<css>" --timeout-ms 15000` |
| Get page text | `get text "body"`  ← use this, NOT eval |
| Get element text | `get text "<selector>"` |
| Get element HTML | `get html "<selector>"`  (selector REQUIRED) |
| Get attribute | `get attr "<selector>" --attr <name>` |
| Get input value | `get value "<selector>"` |
| Count elements | `get count "<selector>"`  (may js_error on CSP sites) |
| Check state | `is visible\|enabled\|checked "<selector>"` |
| Find by role/text | `find role --name "<t>" <role>` · `find text "<t>"` · `find nth --index <n>` |
| Click / hover | `click "<selector>" --snapshot-after` · `hover "<selector>"` |
| Fill input | `fill "<selector>" --text "<value>"`  (NOT for file inputs) |
| Select dropdown | `select "<selector>" --value "<value>"` |
| Checkbox | `check "<selector>"` · `uncheck "<selector>"` |
| Scroll down | `scroll --dy 800` |
| Screenshot | `screenshot --out /tmp/shot.png` |
| Page snapshot | `snapshot --interactive --compact` |
| Enter iframe | `frame "<css>"`  (1 level; `frame main` to exit) |
| Handle JS dialog | `addinitscript --script "window.confirm=()=>true"`  (before trigger) |
| Run JS (unreliable) | `eval "<js>"` — fails on CSP sites; prefer get/find |

## Parallel Browsing with Background Agents

cmux browser supports parallel operation across multiple background sub-agents. Each agent gets its own independent surface — no conflicts.

### When to use parallel browsing
- User asks to research/scrape multiple sites simultaneously
- User says "병렬로", "동시에", "여러 사이트", "한번에 조사"
- Multiple independent URLs need data extraction

### Recipe 6: Parallel Multi-site Research

Spawn background Agent per URL. Each agent prompt MUST include these cmux steps:

```
1. cmux browser open <url>
2. Parse surface ID (macOS): SURF=$(... 2>&1 | grep -oE 'surface:[0-9]+' | head -1)
3. cmux browser $SURF wait --load-state complete --timeout-ms 15000
4. cmux browser $SURF get text "body"   # prefer get text over eval
5. Return extracted content summary
```

Example agent prompt template:
```
Use cmux browser CLI to open <URL> and extract page content.
Steps:
1. Run: cmux browser open <URL>
2. Parse the surface ID (macOS): SURF=$(cmux browser open <URL> 2>&1 | grep -oE 'surface:[0-9]+' | head -1)
3. Run: cmux browser $SURF wait --load-state complete --timeout-ms 15000
4. Run: cmux browser $SURF get text "body"   (prefer get text; eval can fail on CSP sites)
Return: <what to extract> (2-3 sentences max).
```

### Parallel browsing constraints
- Each agent opens its own surface (e.g. surface:59, surface:60, surface:61)
- Screenshot paths must be unique per agent (`--out /tmp/agent-A.png`)
- `close` subcommand is NOT supported — surfaces clean up automatically
- Recommend max 5 concurrent surfaces to avoid memory pressure

## Engine Notes & Known Limitations (verified 2026-06-28 via parallel QA)

**Engine is WKWebView, not Chromium/Playwright.** The CLI exposes a Playwright-style command
surface, but commands that depend on the Chromium/Playwright backend are inactive:
- `network requests|route` → `not_supported on WKWebView`
- `download [wait]` → exists but never fires → **file downloads are NOT supported**

**`eval` / `get count` are unreliable — prefer DOM-access commands.**
- They run via injected JS and **fail with `js_error` on CSP-strict sites** (reproduced on
  Hacker News: even `eval "1+1"` errors, while `get text`/`get html`/`get attr` work fine).
- They are also flaky right after load. `eval` DOES work on most sites (example.com,
  Wikipedia, Vercel apps, lemur.kr) — just never depend on it.
- **Robust pattern:** `get html "body"` → parse with shell/python; replaces `eval JSON.stringify(...)`.

**`wait --load-state complete` can return before elements render.** For element-dependent steps,
wait on the element itself: `wait --selector "#username"` or `wait --text "..."`. This eliminates
the "first eval/find/is returns not_found" race.

**File inputs:** `fill "#file-upload"` → `js_error` (file inputs reject fill). Upload via `eval` +
DataTransfer (`const dt=new DataTransfer(); dt.items.add(new File([..],'n.txt')); input.files=dt.files`)
then click submit, or `eval` + `fetch`+`FormData`.

**Native JS dialogs:** `dialog accept|dismiss` cannot be preset (`No pending dialog`; racing the
native dialog hangs the pipe). **Override BEFORE triggering** via
`addinitscript --script "window.confirm=()=>true"` (also `window.alert` / `window.prompt`).

**Frames:** `frame "<css>"` switches into a **single-level** iframe (`frame main` returns). 2+ level
nesting and `<frameset>` pages aren't reachable by `frame` chaining → use
`eval "window.frames['a'].frames['b'].document.body.innerText"`.

**Selectors:** `nth-child(...)` combos sometimes return `not_found` → use a plain class selector,
or the `find` command (`find role --name "Login" button`, `find text "..."`, `find nth --index N`).

**`--snapshot-after` after `goto`/submit shows the PREVIOUS page** (pre-navigation snapshot).
Always `wait` then re-extract with `get text` to confirm the new state.

**HTTP basic auth:** embed credentials in the URL — `open "https://user:pass@host/path"`.

## Key Tips

- **Prefer `get text`/`get attr`/`get html`/`find`/`is` over `eval`** — DOM access survives CSP and load races.
- Use `wait --selector "<css>"` / `wait --text "<t>"` before interacting with specific elements.
- `snapshot --interactive --compact` is the best way to understand current page state.
- `fill` replaces input values; `type` appends. `fill` does NOT work on file inputs.
- Append `--snapshot-after` for post-action state (stale right after navigation — re-extract).
- Always include `--timeout-ms` in `wait` commands.
- Other verified commands: `get value`, `is visible|enabled|checked`, `hover`, `highlight`,
  `cookies`/`storage`/`state save|load`, `console list`, `errors list`, `viewport`, `addinitscript`.
- For full command reference, see `references/commands.md`
