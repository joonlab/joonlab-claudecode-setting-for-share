---
name: browser-automation
description: >
  Unified browser automation — the single entry point for driving a real web browser: opening/reading/
  scraping pages, filling and submitting web forms, clicking through multi-step flows, taking screenshots or
  PDFs, downloading files from web pages, researching across many sites at once, and operating LOGGED-IN
  web apps, dashboards, admin panels, internal portals, and SaaS/social sites. It routes between two backends
  it wraps: `cmux browser` (fast, deterministic, free — ideal for parallel multi-site scraping and
  repeatable/scheduled logged-in workflows) and `aside` (a real Playwright-engine AI browser with an
  autonomous `aside exec` agent for whole-task delegation, plus file downloads, native dialogs, and cross-app
  account work). Use this skill WHENEVER the user wants to visit/read/scrape a site, fill or submit a web
  form, log into or operate a website or web app, screenshot or PDF a page, download a file from a page, do
  multi-site research, or delegate a "just do X on the web" task — e.g. "이 사이트 열어서 ~", "스크래핑",
  "로그인해서 ~ 해줘", "웹에서 ~ 조사", "병렬로 여러 사이트", "브라우저로 ~", "이 페이지에서 파일 다운로드",
  "폼 작성/제출", "cmux browser로 ~", "aside로 ~" — even if no specific tool is named. All web interaction
  goes through cmux or aside; never fall back to WebFetch, WebSearch, or Chrome MCP tools. (When a dedicated
  skill already covers the domain — Gmail via `gmail`, Drive/Calendar via `gws-*`, YouTube downloads via
  `youtube-download` — prefer that skill; use this for general web and any logged-in site without one.)
---

# Browser Automation

Two CLI backends drive real browsers. This skill picks the right one per task and gives verified commands
for each. **Both keep the user's logged-in sessions in their own persistent profiles**, so both can operate
authenticated sites (verified: Gmail inbox, X home, Google Calendar).

- **`cmux browser`** — low-level, deterministic CLI. Each command is independent, fast (~1s), free (no LLM),
  and every surface is isolated → excellent for parallel fan-out and repeatable/scheduled workflows.
  Engine: **WKWebView** (no file downloads, no network capture).
- **`aside`** — a real AI browser. Two surfaces: `aside repl` (Playwright-compatible JS: snapshot / locator /
  download / dialog / PDF) and `aside exec` (an **autonomous agent** you delegate whole tasks to). Engine:
  full **Playwright** (downloads & dialogs work). `exec` plans, has built-in web search, and works across
  logged-in apps — but costs tokens and is non-deterministic.

## Choose the backend (decision matrix)

| Your need | Use | Why |
|---|---|---|
| Fast, deterministic read/scrape of public site(s) | **cmux** | ~1s/cmd, free, reproducible |
| Many sites at once (parallel fan-out) | **cmux** | each surface is isolated — no contention |
| Repeatable / scheduled logged-in workflow (cron, daily) | **cmux** | free + deterministic + session persists |
| Fill/submit forms, click flows, screenshots | **cmux** (or aside repl) | both do this well |
| **Download / upload a file** | **aside repl** | cmux (WKWebView) cannot download |
| **Native JS dialog** (alert/confirm/prompt) | **aside repl** | `page.on('dialog', …)`; cmux needs an override hack |
| Save a **PDF** of a page | **aside repl** | `page.pdf({ path })` |
| **Delegate a fuzzy multi-step task** ("just do X on the web") | **aside exec** | autonomous agent plans & acts |
| **Cross-app logged-in work** (read Gmail → create Calendar event) | **aside exec** | cookies + internal app APIs |
| Precise, reproducible verification / evidence capture | **cmux** or **aside repl** | scriptable, deterministic |
| Network interception / request capture | neither reliably | cmux = WKWebView unsupported; aside route untested |

**Rule of thumb:** known steps, speed, parallelism, zero cost → **cmux**. Fuzzy autonomy, downloads/dialogs,
cross-app account work → **aside**. A strong hybrid: use **`aside exec`** to do the work, then **cmux or
`aside repl`** to deterministically verify it.

## Golden rules (both backends)

- **All web interaction goes through cmux or aside.** Never substitute WebFetch / WebSearch / Chrome MCP.
  If a backend fails ~3× on a task, report it — don't silently switch tools. (Switching *backends* because
  the task profile changed is fine, but say why.)
- **Logged-in = the user's real accounts.** Both profiles carry live sessions. Treat account actions as
  operating on real data, not a sandbox.
- **Read-only by default. Confirm before irreversible or outward-facing actions** (sending email, posting
  publicly, deleting, paying). For `aside exec`, embed the constraint in the prompt itself
  (e.g. "read only; do not send / delete / invite / post") — Aside honors prompt-level constraints reliably.
- **Verify, don't assume.** Treat an action as unconfirmed until a fresh snapshot/extract shows the expected
  state. If state is unexpected, suspect a missed/stale/wrong-target action before inferring site quirks.

## Quick start

### cmux — deterministic low-level
```bash
# macOS-safe surface parse (BSD grep has no -P / \K)
S=$(cmux browser open "https://example.com" 2>&1 | grep -oE 'surface:[0-9]+' | head -1)
cmux browser $S wait --selector "h1" --timeout-ms 15000   # prefer --selector over bare --load-state
cmux browser $S get text "body"                            # prefer get text / get html over eval
cmux browser $S screenshot --out /tmp/page.png
```
Full command set, recipes, WKWebView limits, selector/eval gotchas → **`references/cmux.md`**.

### aside repl — Playwright, one-shot
```bash
# each `aside repl "<js>"` is a FRESH ephemeral session → pack a multi-step flow into ONE call,
# or write the JS to a file and run:  aside repl "$(cat step.js)"
aside repl "const p=await openTab('https://example.com'); const s=await snapshot(p,{interactive:true}); console.log(s.tree);"
```
Snapshot API, downloads, dialogs, fs sandbox, gotchas → **`references/aside.md`**.

### aside exec — autonomous delegation
```bash
# delegate a whole task; generous timeout (~1–3 min); embed safety constraints in the prompt
aside exec --effort medium "<task>. Read only; do not submit / send / delete / invite."
```
Session continuation (`--session`), cross-app account work, notes → **`references/aside.md`**.

## Parallel / agent-team browsing

- **cmux is parallel-friendly:** each background sub-agent opens its **own surface** (surface:59, :60, …)
  with no cross-talk. This is the default choice for fan-out scraping/research. Give each agent unique
  screenshot paths. Recommended ≤5 concurrent surfaces.
- **aside shares ONE browser instance** across sessions (`listBrowserTabs()` even shows the user's other
  tabs). Parallel `aside` agents can contend over the active tab → operate only on your own `openTab()`
  handle, avoid `attachActiveBrowserTab()`, and keep concurrency modest (2–3).
- Keep total concurrent (sub)agents to ~4–8 (OOM safety) and shut them down when finished.

## Top gotchas (details in references)

- **cmux `eval` / `get count` are flaky** — blocked by CSP on some sites (e.g. Hacker News: even
  `eval "1+1"` errors), and racy right after load. Prefer `get text` / `get attr` / `get html`; fall back to
  `get html "body"` + parse in shell/python.
- **cmux `wait --load-state complete` returns before elements render** → use `wait --selector` / `wait --text`.
- **cmux cannot download files** (WKWebView). Route downloads to aside.
- **aside repl one-shot:** `require` is unavailable; the `fs` global is **sandboxed to the ephemeral agent
  root** (relative `./` only). Write persistent files with `page.screenshot({path})` / `page.pdf({path})`
  (absolute paths OK) or `console.log` the data and save from Bash.
- **aside `page.waitForTimeout()` unsupported** → use the `sleep(ms)` global.
- **aside exec session id is not printed to stdout** → find it under
  `~/.aside/u/<n>/agents/main/sessions/` (newest by mtime) and pass the short id to `--session`.
- **aside requires the Aside.app running** — any `aside` command returning `fetch failed` means the daemon
  isn't reachable; `open -a Aside`, wait a few seconds, retry.

## References
- `references/cmux.md` — cmux full command reference, recipes, WKWebView limits, selector/eval gotchas.
- `references/aside.md` — aside `repl` globals & Playwright API, `exec` usage, sandbox & session notes.
