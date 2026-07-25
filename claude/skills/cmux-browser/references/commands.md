# cmux browser -- Command Reference

> **Base syntax:** `cmux browser [--surface <id|ref|index> | <surface>] <subcommand> [args]`

---

## Table of Contents

1. [Navigation & Targeting](#1-navigation--targeting)
2. [Wait](#2-wait)
3. [DOM Interaction](#3-dom-interaction)
4. [Inspection](#4-inspection)
5. [JavaScript & Injection](#5-javascript--injection)
6. [Frame, Dialog, Download](#6-frame-dialog-download)
7. [State & Session](#7-state--session)
8. [Tabs & Logs](#8-tabs--logs)
9. [Device Emulation](#9-device-emulation)
10. [Performance & Network](#10-performance--network)
11. [Low-level Input](#11-low-level-input)

---

## 1. Navigation & Targeting

### `open` | `open-split` | `new`

```
cmux browser open [url] [--workspace <id|ref|index>] [--window <id|ref|index>]
cmux browser open-split [url] [--workspace <id|ref|index>] [--window <id|ref|index>]
cmux browser new [url] [--workspace <id|ref|index>] [--window <id|ref|index>]
```

Open a URL in the current surface, a new split, or a new surface. Optionally target a specific workspace or window.

```bash
cmux browser open "https://example.com"
cmux browser open-split "https://github.com" --workspace 0
```

### `goto` | `navigate`

```
cmux browser goto <url> [--snapshot-after]
cmux browser navigate <url> [--snapshot-after]
```

Navigate the current surface to the given URL. `--snapshot-after` takes an accessibility snapshot after navigation completes.

```bash
cmux browser goto "https://example.com/login" --snapshot-after
```

### `back` | `forward` | `reload`

```
cmux browser back [--snapshot-after]
cmux browser forward [--snapshot-after]
cmux browser reload [--snapshot-after]
```

Standard browser history navigation and page reload.

```bash
cmux browser back --snapshot-after
cmux browser reload
```

### `url` | `get-url`

```
cmux browser url
cmux browser get-url
```

Return the current page URL.

```bash
cmux browser url
```

### `focus-webview` | `is-webview-focused`

```
cmux browser focus-webview
cmux browser is-webview-focused
```

Focus the webview in the current surface, or check whether it is focused.

```bash
cmux browser focus-webview
```

### `identify`

```
cmux browser identify [--surface <id|ref|index>]
```

Print identifying information (id, ref, index) for the targeted surface.

```bash
cmux browser identify --surface 0
```

---

## 2. Wait

### `wait`

```
cmux browser wait [--selector <css>] [--text <text>] [--url-contains <text> | --url <text>]
                   [--load-state <interactive|complete>] [--function <js>]
                   [--timeout-ms <ms> | --timeout <seconds>]
```

Block until a condition is met. At least one condition flag is required. Conditions: CSS selector appears, text appears on page, URL matches, load state reached, or a JS function returns truthy.

```bash
cmux browser wait --selector "#dashboard" --timeout 10
cmux browser wait --text "Welcome back" --timeout-ms 5000
cmux browser wait --url-contains "/home" --load-state complete
```

---

## 3. DOM Interaction

### `click` | `dblclick` | `hover` | `focus` | `check` | `uncheck` | `scroll-into-view`

```
cmux browser click [--selector <css> | <css>] [--snapshot-after]
cmux browser dblclick [--selector <css> | <css>] [--snapshot-after]
cmux browser hover [--selector <css> | <css>] [--snapshot-after]
cmux browser focus [--selector <css> | <css>] [--snapshot-after]
cmux browser check [--selector <css> | <css>] [--snapshot-after]
cmux browser uncheck [--selector <css> | <css>] [--snapshot-after]
cmux browser scroll-into-view [--selector <css> | <css>] [--snapshot-after]
```

Perform mouse/focus actions on an element matched by CSS selector. The selector can be passed as a positional arg or via `--selector`.

```bash
cmux browser click "#submit-btn"
cmux browser hover --selector ".menu-item" --snapshot-after
cmux browser check "input[name=agree]"
```

### `type` | `fill`

```
cmux browser type [--selector <css> | <css>] [--text <text> | <text>] [--snapshot-after]
cmux browser fill [--selector <css> | <css>] [--text <text> | <text>] [--snapshot-after]
```

Type text into an element (`type` sends keystrokes; `fill` clears then sets the value).

```bash
cmux browser fill "#email" "user@example.com"
cmux browser type --selector "#search" --text "query" --snapshot-after
```

### `press` | `key` | `keydown` | `keyup`

```
cmux browser press [--key <key> | <key>] [--snapshot-after]
cmux browser key [--key <key> | <key>] [--snapshot-after]
cmux browser keydown [--key <key> | <key>] [--snapshot-after]
cmux browser keyup [--key <key> | <key>] [--snapshot-after]
```

Send keyboard events. Key names follow Playwright conventions (e.g. `Enter`, `Tab`, `Control+a`).

```bash
cmux browser press Enter
cmux browser key "Control+a"
```

### `select`

```
cmux browser select [--selector <css> | <css>] [--value <value> | <value>] [--snapshot-after]
```

Select an option from a `<select>` element by value.

```bash
cmux browser select "#country" "US"
cmux browser select --selector "#lang" --value "ko" --snapshot-after
```

### `scroll`

```
cmux browser scroll [--selector <css>] [--dx <n>] [--dy <n>] [--snapshot-after]
```

Scroll an element (or the page if no selector) by the given pixel deltas.

```bash
cmux browser scroll --dy 500
cmux browser scroll --selector ".panel" --dy -200 --snapshot-after
```

---

## 4. Inspection

### `snapshot`

```
cmux browser snapshot [--interactive | -i] [--cursor] [--compact] [--max-depth <n>] [--selector <css>]
```

Capture an accessibility tree snapshot of the page. `--interactive` limits to interactive elements. `--compact` reduces verbosity. `--selector` scopes to a subtree.

```bash
cmux browser snapshot -i --compact
cmux browser snapshot --selector "#main" --max-depth 3
```

### `screenshot`

```
cmux browser screenshot [--out <path>]
```

Take a screenshot of the current surface. Outputs to stdout (base64) or to a file if `--out` is given.

```bash
cmux browser screenshot --out /tmp/page.png
```

### `get`

```
cmux browser get url
cmux browser get title
cmux browser get text [--selector <css> | <css>]
cmux browser get html [--selector <css> | <css>]
cmux browser get value [--selector <css> | <css>]
cmux browser get count [--selector <css> | <css>]
cmux browser get box [--selector <css> | <css>]
cmux browser get styles [--selector <css> | <css>] [--property <name>]
cmux browser get attr [--selector <css> | <css>] [--attr <name> | <name>]
```

Retrieve various properties from the page or a specific element.

```bash
cmux browser get text "#heading"
cmux browser get attr "#logo" --attr src
cmux browser get count ".list-item"
cmux browser get styles "#box" --property background-color
```

### `is`

```
cmux browser is visible [--selector <css> | <css>]
cmux browser is enabled [--selector <css> | <css>]
cmux browser is checked [--selector <css> | <css>]
```

Check element state. Returns `true` or `false`.

```bash
cmux browser is visible "#modal"
cmux browser is checked "input[name=newsletter]"
```

### `find`

```
cmux browser find role [--name <text>] [--exact] <role>
cmux browser find text [--exact] <text>
cmux browser find label [--exact] <text>
cmux browser find placeholder [--exact] <text>
cmux browser find alt [--exact] <text>
cmux browser find title [--exact] <text>
cmux browser find testid [--exact] <text>
cmux browser find first [--selector <css> | <css>]
cmux browser find last [--selector <css> | <css>]
cmux browser find nth [--index <n> | <n>] [--selector <css> | <css>]
```

Locate elements by role, text content, ARIA attributes, test IDs, or positional index. `--exact` requires an exact string match.

```bash
cmux browser find role button --name "Submit"
cmux browser find text "Sign in" --exact
cmux browser find nth 2 --selector ".card"
```

### `highlight`

```
cmux browser highlight [--selector <css> | <css>]
```

Visually highlight matched elements on the page (useful for debugging selectors).

```bash
cmux browser highlight ".error-message"
```

---

## 5. JavaScript & Injection

### `eval`

```
cmux browser eval [--script <js> | <js>]
```

Evaluate a JavaScript expression in the page context and return the result.

```bash
cmux browser eval "document.title"
cmux browser eval --script "window.scrollY"
```

### `addinitscript` | `addscript`

```
cmux browser addinitscript [--script <js> | <js>]
cmux browser addscript [--script <js> | <js>]
```

Inject a script that runs on every page load (before any page scripts). Useful for mocking APIs or injecting polyfills.

```bash
cmux browser addinitscript "window.__TEST_MODE = true"
```

### `addstyle`

```
cmux browser addstyle [--css <css> | <css>]
```

Inject a CSS stylesheet into the page.

```bash
cmux browser addstyle "body { background: #f0f0f0; }"
```

---

## 6. Frame, Dialog, Download

### `frame`

```
cmux browser frame main
cmux browser frame selector [--selector <css>]
```

Switch the operation context to a frame. `main` returns to the top-level frame. `selector` targets a specific `<iframe>` by CSS selector.

```bash
cmux browser frame selector --selector "iframe#editor"
cmux browser frame main
```

### `dialog`

```
cmux browser dialog accept [text]
cmux browser dialog dismiss [text]
```

Handle a browser dialog (alert, confirm, prompt). Optionally provide text for prompt dialogs.

```bash
cmux browser dialog accept
cmux browser dialog accept "my input"
cmux browser dialog dismiss
```

### `download`

```
cmux browser download [wait] [--path <path>] [--timeout-ms <ms> | --timeout <seconds>]
```

Manage file downloads. `wait` blocks until a download completes. `--path` specifies save location.

```bash
cmux browser download wait --path /tmp/report.pdf --timeout 30
```

---

## 7. State & Session

### `cookies`

```
cmux browser cookies get [--name <name>] [--url <url>] [--domain <domain>] [--all]
cmux browser cookies set --name <name> --value <value> [--url <url>] [--domain <domain>] [--path <path>] [--expires <unix>] [--secure]
cmux browser cookies clear [--name <name>] [--domain <domain>] [--all]
```

Get, set, or clear browser cookies. Use `--all` to operate on all cookies.

```bash
cmux browser cookies get --name session_id
cmux browser cookies set --name theme --value dark --domain example.com
cmux browser cookies clear --all
```

### `storage`

```
cmux browser storage local get [--key <key>] [--all]
cmux browser storage local set --key <key> --value <value>
cmux browser storage local clear
cmux browser storage session get [--key <key>] [--all]
cmux browser storage session set --key <key> --value <value>
cmux browser storage session clear
```

Read, write, or clear localStorage and sessionStorage.

```bash
cmux browser storage local get --key user_prefs
cmux browser storage session set --key token --value "abc123"
cmux browser storage local clear
```

### `state`

```
cmux browser state save <path>
cmux browser state load <path>
```

Save or restore the full browser state (cookies, storage, etc.) to/from a file.

```bash
cmux browser state save /tmp/session.json
cmux browser state load /tmp/session.json
```

---

## 8. Tabs & Logs

### `tab`

```
cmux browser tab new [url]
cmux browser tab list
cmux browser tab switch <index>
cmux browser tab close [index]
cmux browser tab <index>
```

Manage browser tabs. `tab <index>` is shorthand for `tab switch <index>`.

```bash
cmux browser tab new "https://example.com"
cmux browser tab list
cmux browser tab switch 2
cmux browser tab close 1
```

### `console`

```
cmux browser console list
cmux browser console clear
```

List or clear console messages captured from the page.

```bash
cmux browser console list
cmux browser console clear
```

### `errors`

```
cmux browser errors list
cmux browser errors clear
```

List or clear page errors (uncaught exceptions, network failures, etc.).

```bash
cmux browser errors list
```

---

## 9. Device Emulation

### `viewport`

```
cmux browser viewport <width> <height>
```

Set the viewport size in pixels.

```bash
cmux browser viewport 375 812
cmux browser viewport 1920 1080
```

### `geolocation` | `geo`

```
cmux browser geolocation <latitude> <longitude>
cmux browser geo <latitude> <longitude>
```

Emulate a geographic location.

```bash
cmux browser geo 37.5665 126.9780
```

### `offline`

```
cmux browser offline <true|false>
```

Toggle offline mode emulation.

```bash
cmux browser offline true
cmux browser offline false
```

---

## 10. Performance & Network

### `trace`

```
cmux browser trace start [path]
cmux browser trace stop [path]
```

Start or stop a performance trace. Optionally specify a file path for the trace output.

```bash
cmux browser trace start /tmp/trace.json
cmux browser trace stop /tmp/trace.json
```

### `network`

```
cmux browser network route <pattern> [--abort] [--body <text>]
cmux browser network unroute <pattern>
cmux browser network requests
```

Intercept and mock network requests. `route` sets up an intercept (abort or respond with custom body). `unroute` removes it. `requests` lists captured requests.

```bash
cmux browser network route "**/api/ads" --abort
cmux browser network route "**/api/user" --body '{"name":"test"}'
cmux browser network unroute "**/api/ads"
cmux browser network requests
```

### `screencast`

```
cmux browser screencast start
cmux browser screencast stop
```

Start or stop a screencast (continuous frame capture).

```bash
cmux browser screencast start
cmux browser screencast stop
```

---

## 11. Low-level Input

### `input`

```
cmux browser input mouse [args...]
cmux browser input keyboard [args...]
cmux browser input touch [args...]
```

Low-level input events for mouse, keyboard, and touch. These bypass the high-level DOM interaction commands and send raw input events.

Aliases: `input_mouse`, `input_keyboard`, `input_touch`.

```bash
cmux browser input mouse move 100 200
cmux browser input mouse click 100 200
cmux browser input keyboard type "hello"
cmux browser input touch tap 150 300
```
