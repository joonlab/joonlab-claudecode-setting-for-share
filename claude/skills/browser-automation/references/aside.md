# aside — reference

Aside is a real **AI browser** (full Playwright engine). Two surfaces:
- `aside repl "<js>"` — Playwright-compatible JS for deterministic, low-level control (snapshot, locator,
  download, dialog, PDF).
- `aside exec "<prompt>"` — an **autonomous agent** you delegate whole tasks to.

Both share **one browser instance** carrying the user's logged-in sessions.

**Requires the Aside.app to be running.** If any `aside` command returns `fetch failed`, the app/daemon
isn't reachable — launch it and wait a few seconds for the local server to boot, then retry:
```bash
open -a Aside
until aside account status 2>&1 | grep -q "signed in"; do sleep 1; done   # wait for the daemon
```

Inspect real usage first:
```bash
aside --help ; aside exec --help ; aside repl --help
aside account list        # verify signed-in account
```

---

## aside repl

### Execution model & sandbox (IMPORTANT)
- `aside repl "<code>"` (code as a CLI arg) runs a **fresh ephemeral session per invocation** — top-level
  bindings do NOT persist across separate Bash calls. **Pack a whole multi-step flow into ONE call**, or use
  the interactive PTY session.
- Robust quoting: write the JS to a file, then `aside repl "$(cat script.js)"` (command substitution passes
  it as one literal arg, quotes and all).
- `require` is **not available** (`typeof require === "undefined"`). Use only the provided globals.
- The `fs` global IS available but is **sandboxed to the agent root** (`pwd` →
  `~/.aside/u/<n>/agents/main/sessions/<id>/`, which is EPHEMERAL). Relative `./artifacts/…` works; absolute
  paths outside the root fail with `Path escapes agent root`.
- For **persistent, user-visible files** use `page.screenshot({ path })` / `page.pdf({ path })` — these accept
  ABSOLUTE paths anywhere (NOT sandboxed). Otherwise `console.log()` the data and save from Bash.
- `page.waitForTimeout()` is **not supported** → use the `sleep(ms)` global. `page` is the global active page
  (there is no `tab.page`). `waitForLoadState('networkidle')` is redundant after `openTab()`.

### Globals
- `page` — current Playwright `Page`; `tabs` — pages in this session.
- `openTab(url)` / `closeTab(tab)` — ALWAYS use these for tabs (never `page.context().newPage()`/`page.close()`).
- `listBrowserTabs()` — list open Aside Browser tabs (incl. the user's real tabs) without attaching.
- `attachBrowserTab(targetId)` / `attachActiveBrowserTab()` — attach an existing tab (avoid in parallel agents).
- `snapshot(page, options?)` → `{ tree, diff }` — **primary page-reading API** (see below).
- `annotatedScreenshot(page)` → `{ base64Image }` (no path) · `page.screenshot({path})` · `page.pdf({path, format})`.
- `fetch(url)` — cookie-bearing HTTP (safe same-origin / trusted direct-download GET/HEAD only).
- `fs`, `path`, `Buffer`, `sleep`, `display`, `pwd`. Always `console.log()` results.

### snapshot() — primary reading API
```ts
snapshot(page, {
  interactive?: boolean,   // clickable/focusable elements only
  showHidden?: boolean,    // include hidden (collapsed nav, aria-hidden)
  ref?: string,            // narrow to a ref, e.g. "e31"
  selector?: string,       // narrow to CSS, e.g. '[role="dialog"]'  (tree shows ARIA roles, param is CSS)
}) → { tree, diff }
```
- Returns a compact accessibility tree with unique ref IDs (`e12`, `f1e1`). Includes title, URL, child-iframe
  contents, and off-screen elements. Pass refs straight to `page.locator('e31')` — never mix into CSS.
- Each new snapshot invalidates earlier refs. Print `tree` first; after an action print `diff` only.
- NEVER truncate a snapshot with substring/slice. Reading escalation:
  `snapshot({interactive:true})` → `snapshot()` → wait+snapshot if still changing → `annotatedScreenshot`.

### Recipes
```js
// Read
const p = await openTab('https://example.com');
const s = await snapshot(p, { interactive: true });
console.log(s.tree);

// Form (locators by ref or CSS)
await p.locator('#username').fill('tomsmith');
await p.locator('#password').fill('secret');
await p.locator("button[type='submit']").click();
console.log((await snapshot(p)).diff, p.url());

// Download (fetch + fs to sandboxed ./, or page.pdf/screenshot to absolute path)
const href = new URL(await p.locator('a').first().getAttribute('href'), p.url()).href;
const res = await fetch(href);
await fs.writeFile('./artifacts/download.bin', Buffer.from(await res.arrayBuffer()));  // ./ = ephemeral root
console.log(res.status, res.headers.get('content-type'));

// Native JS dialog
p.on('dialog', d => d.accept());
await p.locator("button[onclick='jsAlert()']").click();
console.log(await p.locator('#result').innerText());

// PDF / screenshot to a PERSISTENT absolute path
await p.pdf({ path: '/tmp/page.pdf', format: 'A4' });
await p.screenshot({ path: '/tmp/page.png' });
```

### Parallel note
All repl/exec sessions share ONE browser. In parallel agents, operate only on your own `openTab()` handle,
avoid `attachActiveBrowserTab()`, keep concurrency modest (2–3). `listBrowserTabs()` will show other agents'
and the user's tabs — that's expected, not a bug.

---

## aside exec — autonomous agent

Delegate a whole task; Aside plans and acts. It shows thinking/tool status and runs to completion.

```bash
aside exec --effort medium "<task>. Read only; do not submit/send/delete/invite/post." 2>&1 | tee run.log
```

- Give a **generous timeout** — heavy tasks take ~1–3 min. `--effort medium` is a good default
  (choices: off|minimal|low|medium|high|xhigh|ultrabrowse).
- Built-in `websearch` / `webfetch` tools (not just the browser); parallelizes multi-source tasks and falls
  back to `fetch()` for SPA content the accessibility tree misses.
- Works across the user's **logged-in accounts** via cookies + internal app APIs (verified: Gmail read via
  internal sync API without opening a tab; Google Calendar read + event creation).
- **Embed safety constraints directly in the prompt** — Aside honors them reliably (verified across
  read-only and reversible-write tests). Prefer self-contained, reversible writes (e.g. a self calendar
  event you can delete) over outward-facing actions.
- exec writes **persist** across sessions (an event created in one session was read back from a later one).

### Session continuation
`--session <id>` resumes prior context (remembers tabs, what to click). Caveat: the session id is **not
printed to stdout**. Find it and pass the SHORT id:
```bash
ID=$(ls -t ~/.aside/u/0/agents/main/sessions/ | head -1 | sed 's/^[0-9-]*_//')
aside exec --session "$ID" --effort medium "continue: <next step>"
```

### When to prefer exec vs repl
- **exec**: fuzzy/underspecified task, cross-app account work, "just get me X", planning needed.
- **repl**: exact deterministic steps, evidence capture, verification of what exec did, tight loops.
