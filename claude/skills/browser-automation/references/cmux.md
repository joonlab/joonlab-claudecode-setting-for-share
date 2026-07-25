# cmux browser — reference

Low-level, deterministic browser CLI. Engine: **WKWebView** (Playwright-style command surface, but
Chromium/Playwright-only features like downloads & network capture are inactive). Fast (~1s/cmd), free,
each surface isolated. Logged-in sessions persist in cmux's own profile.

## Surface model
```bash
cmux browser open https://example.com     # → OK surface=surface:7 …
cmux browser surface:7 <subcommand> [args] [flags]
```
`close` is NOT supported — surfaces clean up automatically. macOS surface parse:
```bash
S=$(cmux browser open "<url>" 2>&1 | grep -oE 'surface:[0-9]+' | head -1)
```

## Core workflow
`open → wait → snapshot/extract → interact → verify`

```bash
S=$(cmux browser open "https://example.com" 2>&1 | grep -oE 'surface:[0-9]+' | head -1)
cmux browser $S wait --selector "h1" --timeout-ms 15000   # element-wait is more reliable than --load-state
cmux browser $S get text "body"
```

## Command quick reference

| Task | Command |
|------|---------|
| Open URL | `cmux browser open <url>` |
| Wait for load | `wait --load-state complete --timeout-ms 15000` |
| Wait for element (more reliable) | `wait --selector "<css>" --timeout-ms 15000` |
| Wait for text | `wait --text "<t>" --timeout-ms 10000` |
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
| Type (append) | `type "<selector>" --text "<value>"` |
| Select dropdown | `select "<selector>" --value "<value>"` |
| Checkbox | `check "<selector>"` · `uncheck "<selector>"` |
| Scroll | `scroll --dy 800` |
| Screenshot | `screenshot --out /tmp/shot.png` |
| Page snapshot | `snapshot --interactive --compact` |
| Navigate | `goto <url> --snapshot-after` · `back` · `forward` · `reload` |
| Enter iframe | `frame "<css>"`  (1 level; `frame main` to exit) |
| Handle JS dialog | `addinitscript --script "window.confirm=()=>true"`  (BEFORE the trigger) |
| Run JS (unreliable) | `eval "<js>"` — fails on CSP sites; prefer get/find |

Other verified commands: `cookies`/`storage`/`state save|load`, `console list`, `errors list`, `viewport`,
`geolocation`. (`network`, `download`, `trace`, `screencast` exist but are **inactive on WKWebView**.)

## Recipes

### Read & summarize
```bash
S=$(cmux browser open "https://en.wikipedia.org/wiki/Web_browser" 2>&1 | grep -oE 'surface:[0-9]+' | head -1)
cmux browser $S wait --selector "#firstHeading" --timeout-ms 15000
cmux browser $S get text "#firstHeading"
cmux browser $S get text "#mw-content-text"
```

### Structured extraction (robust, eval-free)
```bash
cmux browser $S get attr "a.primary" --attr href
cmux browser $S get html "body" | python3 -c "import sys,re; html=sys.stdin.read(); print(re.findall(r'…', html))"
```
`get html "body"` + external parse fully replaces `eval JSON.stringify(...)` and survives CSP.

### Form fill & submit
```bash
cmux browser $S fill "#username" --text "user"
cmux browser $S fill "#password" --text "$PW"
cmux browser $S select "#country" --value "KR"
cmux browser $S check "#agree"
cmux browser $S click "button[type='submit']" --snapshot-after
cmux browser $S wait --text "Welcome" --timeout-ms 10000
```

### Multi-page navigation
```bash
cmux browser $S goto "https://site/page2" --snapshot-after
cmux browser $S wait --load-state complete --timeout-ms 10000
cmux browser $S back
```

### iframe
```bash
cmux browser $S frame "iframe#editor"     # enter (1 level)
cmux browser $S get text "#tinymce"
cmux browser $S frame main                # exit
# nested frames (2+ levels) aren't reachable by chaining → use eval window.frames chain
```

### HTTP basic auth
```bash
cmux browser open "https://user:pass@host/path"
```

## Known limitations & gotchas (verified)

- **Engine is WKWebView, not Chromium/Playwright.** `network requests|route` → `not_supported`;
  `download [wait]` exists but never fires → **file downloads are NOT supported** (use aside).
- **`eval` / `get count` are unreliable.** They run injected JS and **fail with `js_error` on CSP-strict
  sites** (reproduced on Hacker News — even `eval "1+1"` errors, while `get text`/`get html`/`get attr`
  work fine). Also racy right after load. `eval` DOES work on most sites (example.com, Wikipedia, Vercel
  apps) — just never depend on it. Robust pattern: `get html "body"` + parse externally.
- **`wait --load-state complete` can return before elements render** → for element ops use
  `wait --selector "<css>"` / `wait --text "<t>"`. Eliminates the "first eval/find/is returns not_found" race.
- **File inputs:** `fill "#file-upload"` → `js_error`. (For uploads, prefer aside.)
- **Native JS dialogs:** `dialog accept|dismiss` cannot be preset (`No pending dialog`; racing hangs the
  pipe). Override BEFORE triggering: `addinitscript --script "window.confirm=()=>true"` (also `alert`/`prompt`).
- **Frames:** `frame "<css>"` is single-level (`frame main` returns). 2+ nesting / `<frameset>` →
  `eval "window.frames['a'].frames['b'].document.body.innerText"`.
- **Selectors:** `nth-child(...)` combos sometimes return `not_found` → use a plain class selector, or `find`.
- **`--snapshot-after` after `goto`/submit shows the PREVIOUS page** (pre-navigation) → always `wait` then
  re-extract with `get text` to confirm the new state.

## Parallel fan-out
Each background agent opens its own surface (surface:59, :60, …) — no conflicts. Give each a unique
screenshot path (`--out /tmp/agent-A.png`). Recommend ≤5 concurrent surfaces. This is cmux's strongest
differentiator: cheap, isolated, deterministic parallelism.
