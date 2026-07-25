---
name: claude-history-viewer
description: Set up a web-based Claude Code conversation history viewer with FastAPI backend. This skill should be used when the user wants to view, search, or manage their Claude Code conversation history through a web interface, or when they ask about setting up a history viewer, conversation browser, or session manager for Claude Code. Provides tag management, session rename/delete, iTerm2 resume integration, and auto-refresh capabilities. Requires macOS with iTerm2 for full Resume functionality.
---

# Claude Code History Viewer

This skill guides the setup of a local web-based viewer for Claude Code conversation history. The viewer provides searchable, filterable access to all Claude Code sessions with features like tag management, session resume (iTerm2 integration), rename, delete, and markdown export.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                      Web Browser                             │
│                  (history-viewer.html)                       │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP (fetch API)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Server                             │
│                  (history-server.py)                         │
│  ┌─────────────┬─────────────┬─────────────┬──────────────┐ │
│  │ /api/tags   │ /api/rename │ /api/delete │ /api/resume  │ │
│  └─────────────┴─────────────┴─────────────┴──────────────┘ │
└─────────────────────────┬───────────────────────────────────┘
                          │ File I/O
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    ~/.claude/                                │
│  ┌──────────────────┐  ┌──────────────────┐                 │
│  │ sessions-index.json │  │ session-tags.json │              │
│  │ session-names.json  │  │ projects/          │              │
│  └──────────────────┘  └──────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

## File Structure

```
~/.claude/
├── history-server.py      # FastAPI backend server (main)
├── history-viewer.html    # Frontend web page
├── update-index.py        # Session index generation script
├── sessions-index.json    # Session index (auto-generated)
├── session-tags.json      # Tag data storage
├── session-names.json     # Custom session name storage
├── session-descriptions.json  # Session description storage
├── migrate-claude-project-paths.py  # Session migration script
└── projects/              # Claude Code session files
    └── <encoded-paths>/
        └── *.jsonl
```

## Setup Process

### Step 1: Verify Prerequisites

Ensure required components exist:

1. **Python 3.8+**: Required for FastAPI server
   ```bash
   python3 --version
   ```

2. **Required Python packages**:
   ```bash
   pip install fastapi uvicorn pydantic
   ```

3. **Claude Code directory**: Must exist with conversation data
   ```bash
   ls -la ~/.claude/projects/
   ```

4. **iTerm2** (macOS only, for Resume functionality):
   ```bash
   ls /Applications/iTerm.app
   ```

### Step 2: Deploy Files

Copy the bundled files from this skill to the Claude directory:

```bash
SKILL_DIR="<path-to-this-skill>"
CLAUDE_DIR="$HOME/.claude"

# Copy main files
cp "$SKILL_DIR/assets/history-viewer.html" "$CLAUDE_DIR/"
cp "$SKILL_DIR/scripts/history-server.py" "$CLAUDE_DIR/"
cp "$SKILL_DIR/scripts/update-index.py" "$CLAUDE_DIR/"
cp "$SKILL_DIR/scripts/migrate-claude-project-paths.py" "$CLAUDE_DIR/"
cp "$SKILL_DIR/scripts/build-semantic-index.py" "$CLAUDE_DIR/"   # 시맨틱/하이브리드 검색용
```

### Step 3: Initialize Data Files

Create the data storage files if they don't exist:

```bash
[ ! -f ~/.claude/session-names.json ] && echo "{}" > ~/.claude/session-names.json
[ ! -f ~/.claude/session-tags.json ] && echo "{}" > ~/.claude/session-tags.json
[ ! -f ~/.claude/session-descriptions.json ] && echo "{}" > ~/.claude/session-descriptions.json
```

### Step 4: Create Alias (Optional but Recommended)

For convenient access, add an alias to `~/.zshrc` or `~/.bashrc`:

```bash
alias claude-history="cd ~/.claude && python3 history-server.py --host 127.0.0.1 --port 8080"
```

## Usage

### Starting the Server

```bash
cd ~/.claude && python3 history-server.py --host 127.0.0.1 --port 8080
```

**Options:**

| Option | Default | Description |
|--------|---------|-------------|
| `--host` | `127.0.0.1` | Host to bind |
| `--port` | `8080` | Port number |
| `--skip-index` | `false` | Skip index update on startup |

### Accessing the Viewer

Open a browser and navigate to:
```
http://127.0.0.1:8080/history-viewer.html
```

### Manual Index Update

To refresh the index without starting the server:
```bash
python3 ~/.claude/update-index.py
```

### Semantic Search Index (optional)

Keyword (lexical FTS5) search covers **all** sessions and needs no extra step. To also enable
**semantic** and **hybrid** search over your **curated (named) sessions**, build the embedding index:

```bash
python3 ~/.claude/build-semantic-index.py            # incremental (named sessions, changed only)
python3 ~/.claude/build-semantic-index.py --full     # full rebuild
python3 ~/.claude/build-semantic-index.py --status   # coverage
```

- Embeds each named session's **cleaned conversation text** (user + Claude answers, pulled from
  `search-index.db`'s `fts` table — tool text is never included) with `gemini-embedding-001` (768d)
  into `semantic-index.db`. Requires `GEMINI_PAID_API_KEY` (env or macOS keychain); without it,
  search silently stays keyword-only.
- **Not** run by the server's 60-second auto-refresh (cost/latency). Re-run manually after you
  curate/name more sessions — the curated set = whatever is in `session-names.json`.

## Features

### Session Management

| Feature | Description |
|---------|-------------|
| **List View** | Display all Claude Code sessions sorted by time |
| **Search** | Two orthogonal controls: **범위(scope)** = which field, and **방식(mode)** = keyword/semantic/hybrid (see below) |
| **Filtering** | Filter by date range, tags, or project |
| **Detail View** | View full conversation with markdown rendering |
| **Description** | Add descriptions to sessions for better organization |

### Search: scope (범위) × mode (방식)

**scope** picks which text is matched. Conversation text (`content`) and tool text (`deep`) are
separated at index time, so **tool inputs/outputs never pollute normal search** — they only appear
when you explicitly pick 심층/Deep:

| scope | matches |
|-------|---------|
| 전체 (all) | title + content + tags + description (**tool text excluded**) |
| 내용만 (content) | user input + Claude answers only |
| 제목 + 내용 · 제목만 · 태그만 · 설명만 | the named field(s) |
| 심층 (deep) ⚠ | tool inputs/outputs + subagent/meta text (opt-in) |

**mode** (applies to the content-matching path; `deep` is always keyword):

| mode | engine | coverage |
|------|--------|----------|
| 키워드 (keyword) | FTS5 trigram + bm25 | all sessions |
| 하이브리드 (hybrid) | keyword + semantic fused by **RRF** `1/(60+rank)` | all (keyword) + curated (semantic) |
| 의미 (semantic) | query embedding → cosine over curated vectors | curated (named) sessions only |

Semantic/hybrid force **relevance ordering**. If the semantic index or API key is missing, the server
auto-downgrades to keyword and the UI shows a "의미 인덱스 없음 → 키워드로 표시" badge.
The `/api/search` endpoint takes `q`, `scope`, `mode`, `limit`.

**Rebuild button (🧠 의미 인덱스 갱신):** next to the mode selector. It POSTs `/api/build-semantic-index`
(runs `build-semantic-index.py` server-side, incremental) and shows the coverage. Press it after you
name new sessions to fold them into semantic/hybrid search — no terminal needed. On load, the button
area shows current coverage via `GET /api/semantic-status`.

### Tag System

| Feature | Description |
|---------|-------------|
| **Add Tags** | Add multiple tags at once (comma-separated) |
| **Remove Tags** | Click × button next to tag |
| **named Tag** | Auto-displayed for named sessions (cannot be removed) |
| **Tag Filter** | Multi-select checkbox filtering |

### Session Actions

| Button | Function |
|--------|----------|
| **Resume** | Opens session in iTerm2 (new tab/window options) |
| **Rename** | Set custom session name (stored in session-names.json) |
| **Description** | Add/edit session description (stored in session-descriptions.json) |
| **Delete** | Delete session file with confirmation |
| **Copy MD** | Copy conversation as Markdown to clipboard |
| **Save MD** | Download conversation as Markdown file |
| **Copy Full** | Copy with full tool usage details |
| **Save Full** | Download with full tool usage details |

### Resume Options (macOS + iTerm2)

| Option | Description |
|--------|-------------|
| **iTerm2 New Tab** | Open session in new tab of current iTerm2 window |
| **iTerm2 New Window** | Open session in new iTerm2 window |
| **Copy Command** | Copy resume command to clipboard |

### Auto-Refresh

The viewer automatically updates the index and checks for new sessions every 60 seconds.

## API Endpoints

### Tag Management

```http
GET /api/tags
# Get all session tags

GET /api/tags/{session_id}
# Get tags for specific session

POST /api/tags/add
Content-Type: application/json
{
  "session_id": "uuid",
  "tags": "tag1, tag2, tag3"
}

POST /api/tags/remove
Content-Type: application/json
{
  "session_id": "uuid",
  "tag": "tag-to-remove"
}
```

### Session Rename

```http
GET /api/names
# Get all custom session names

POST /api/rename
Content-Type: application/json
{
  "session_id": "uuid",
  "name": "New Name"  // null to remove name
}
```

### Session Description

```http
GET /api/descriptions
# Get all session descriptions

GET /api/descriptions/{session_id}
# Get description for specific session

POST /api/description
Content-Type: application/json
{
  "session_id": "uuid",
  "description": "Session description text"  // null to remove description
}
```

### Session Delete

```http
POST /api/delete
Content-Type: application/json
{
  "session_id": "uuid",
  "project_folder": "-Users-me-Desktop-project",
  "file_name": "uuid.jsonl"
}
```

### Resume (iTerm2)

```http
POST /api/resume
Content-Type: application/json
{
  "session_id": "uuid",
  "project_path": "$HOME/Desktop/project",
  "skip_permissions": false,
  "open_in": "tab"  // "tab" or "window"
}
```

### Index Update

```http
POST /api/update-index
# Regenerate sessions-index.json
```

### Semantic Index (build / status)

```http
GET /api/semantic-status
# → {available, status}  — coverage line, no build

POST /api/build-semantic-index?full=false
# Runs build-semantic-index.py (incremental; full=true rebuilds all).
# → {ok, returncode, message, status}. Requires GEMINI_PAID_API_KEY in the
#   server process env (pm2: restart with --update-env) or macOS keychain.
```

## Migrating Sessions After Folder Moves

Claude Code stores sessions in `~/.claude/projects/<encoded-path>/` where the path is encoded by replacing non-alphanumeric characters with `-`. When moving project folders, `claude --resume` breaks because the encoded path no longer matches.

### Migration Script

```bash
# Dry-run first (default)
python3 ~/.claude/migrate-claude-project-paths.py \
  --moves "/path/to/moves.csv"

# Apply changes
python3 ~/.claude/migrate-claude-project-paths.py \
  --moves "/path/to/moves.csv" \
  --apply

# Update index after migration
python3 ~/.claude/update-index.py
```

The moves.csv format:
```csv
src,dst,kind,reason
$HOME/Desktop/old_project,$HOME/Projects/old_project,dir,reorganization
```

### Manual Single Folder Migration

```bash
python3 ~/.claude/migrate-claude-project-paths.py \
  --pair "/old/path" "/new/path" \
  --apply
```

## Troubleshooting

### Server won't start

```bash
# Check FastAPI installation
pip install fastapi uvicorn

# Check port availability
lsof -i :8080
```

### Sessions not appearing

```bash
# Manual index update
python3 ~/.claude/update-index.py

# Check projects folder
ls -la ~/.claude/projects/
```

### Resume not working (macOS)

1. Ensure iTerm2 is installed: `ls /Applications/iTerm.app`
2. Grant automation permissions: System Preferences > Security & Privacy > Privacy > Automation
3. Test AppleScript manually:
   ```bash
   osascript -e 'tell application "iTerm2" to activate'
   ```

### "No conversation found" after moving folders

Run the migration script:
```bash
python3 ~/.claude/migrate-claude-project-paths.py \
  --pair "/old/path" "/new/path" \
  --apply

python3 ~/.claude/update-index.py
```

### Detail view stuck in the past on a long-running session (list is up to date, detail is not)

**Symptom:** The session list / search reflects the newest message count, but clicking a session opens a detail view that stops at an older point — the latest messages are missing. Most visible on sessions that stay alive for days (large, actively-growing `.jsonl`).

**Cause:** Pure browser cache — the server is fine (`curl` always returns the full file). The list/search fetch `sessions-index.json?t=<Date.now()>` (cache-busted → always fresh), but the detail view fetches the raw `.jsonl` from the `/projects` StaticFiles mount **without** a cache-buster. Starlette `StaticFiles` only sends `Last-Modified`/`ETag` and no `Cache-Control`, so the browser applies **heuristic caching** and reuses a stale copy (captured when the file was smaller) without revalidating.

**Fix (two layers, both shipped in this skill's bundled files):**

1. Frontend — force revalidation on the raw `.jsonl` fetch(es) in `history-viewer.html` (`loadSession`, and the ancestor-chain loader if present):
   ```js
   const response = await fetch(`projects/${projectFolder}/${fileName}`, { cache: 'no-cache' });
   ```
2. Server — add a middleware in `history-server.py` (right after the CORS middleware) so `/projects`, the viewer HTML, and the index JSONs always revalidate:
   ```python
   @app.middleware("http")
   async def add_revalidate_headers(request, call_next):
       response = await call_next(request)
       path = request.url.path
       if (path.startswith('/projects') or path.endswith('.html') or path == '/'
               or path.endswith('sessions-index.json') or path.endswith('search-index.json')
               or path.endswith('ghost-sessions.json')):
           response.headers['Cache-Control'] = 'no-cache'
       return response
   ```

`no-cache` (not `no-store`) keeps the cache but revalidates every time → `304` when unchanged (cheap), `200` when the file grew. Verify with:
```bash
# should include: cache-control: no-cache
curl -sI "http://127.0.0.1:8080/projects/<folder>/<session>.jsonl" | grep -i cache-control
# same ETag → 304 (revalidation works, cache reused)
curl -s -o /dev/null -w "%{http_code}\n" -H 'If-None-Match: "<etag>"' \
  "http://127.0.0.1:8080/projects/<folder>/<session>.jsonl"
```
After deploying, hard-refresh the viewer tab once (`Cmd+Shift+R`) to load the updated HTML.

## Keyboard Shortcuts

| Shortcut | Function |
|----------|----------|
| `Cmd + F` | Search within conversation |
| `Enter` | Next search result |
| `Shift + Enter` | Previous search result |
| `Escape` | Close search |

## Platform Notes

### macOS (Full Support)
- All features available
- Resume uses AppleScript to control iTerm2
- Full automation support

### Linux / Windows (Partial Support)
- Session viewing, search, filtering work
- Tag/Rename/Delete work via API
- Resume limited to "Copy Command" option (no iTerm2 integration)
- Consider adapting the AppleScript to use platform-specific terminal automation

## Dependencies

### Python Packages
```bash
pip install fastapi uvicorn pydantic
```

### System Requirements
- **Python 3.8+**
- **macOS** (for full Resume functionality)
- **iTerm2** (for Resume feature)
