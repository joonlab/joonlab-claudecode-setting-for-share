#!/usr/bin/env python3
"""
Claude History Index Updater
Run this script to update the sessions index after new conversations.
Extracts original Korean folder names from session files.

Updated: 2025-12-15 - Resume path fix: migrate sessions instead of mapping paths in index
Updated: 2026-01-24 - Incremental update mode for faster refresh
"""

import json
import os
import re
import shutil
import sqlite3
import unicodedata
import tempfile
import argparse
import time
from pathlib import Path
from datetime import datetime

# ===== 검색 텍스트 추출 정책 =====
# conv: 사용자가 직접 입력한 메시지 + 어시스턴트 답변 텍스트 (기본 검색 대상)
# deep: 도구 입력/출력, 서브에이전트(sidechain)·메타 텍스트 (Deep 검색 전용)
# 시스템 주입 텍스트(<system-reminder>, CLAUDE.md/메모리 주입 등)는 양쪽 모두에서 제외
SYSTEM_TEXT_PREFIXES = ('Caveat:', '<command-', '<local-command-',
                        '<system-reminder', '<task-notification')
SYS_REMINDER_RE = re.compile(r'<system-reminder>.*?(?:</system-reminder>|\Z)', re.DOTALL)
DEEP_BLOCK_CAP = 8000        # 도구 입출력 블록당 최대 문자 (거대 파일 덤프 방지)
DEEP_TOTAL_CAP = 3_000_000   # 세션당 deep 텍스트 총량 캡


def clean_conv_text(text):
    """대화 텍스트에서 시스템 주입 스팬 제거 + NFC 정규화."""
    if not text:
        return ''
    if '<system-reminder>' in text:
        text = SYS_REMINDER_RE.sub(' ', text)
    return unicodedata.normalize('NFC', text).strip()


def atomic_write_json(path, data, **kwargs):
    """원자적으로 JSON 파일 쓰기 (임시 파일 → rename)

    파일 쓰기 중 다른 프로세스가 읽으면 race condition이 발생할 수 있음.
    임시 파일에 먼저 쓴 후 rename하면 원자적으로 파일이 교체됨.
    """
    dir_path = path.parent
    with tempfile.NamedTemporaryFile('w', dir=dir_path, delete=False,
                                      suffix='.tmp', encoding='utf-8') as f:
        json.dump(data, f, **kwargs)
        temp_path = f.name
    os.rename(temp_path, str(path))


def extract_cwd_from_file(jsonl_file):
    """Extract the original cwd (working directory) from a jsonl file."""
    try:
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    if 'cwd' in data and data['cwd']:
                        return data['cwd']
                except:
                    continue
    except:
        pass
    return None

def get_folder_cwd(project_folder):
    """Get cwd from any file in the project folder (including agent files)."""
    # First try non-agent files
    for jsonl_file in project_folder.glob('*.jsonl'):
        cwd = extract_cwd_from_file(jsonl_file)
        if cwd:
            return cwd
    return None


def parse_session_file(jsonl_file, project_name, folder_name, session_names):
    """Parse a single session file and return session data.

    searchableContent(conv) = 사용자 입력 + 어시스턴트 답변 텍스트만.
    _deepContent(deep) = 도구 입출력, 서브에이전트(sidechain)·메타 텍스트.
    시스템 주입(<system-reminder>, Caveat, <command-*>)은 검색 대상에서 제외.
    """
    session_id = jsonl_file.stem
    file_size = jsonl_file.stat().st_size
    modified_time = jsonl_file.stat().st_mtime

    try:
        conv_texts = []
        deep_texts = []
        deep_len = 0
        first_user_msg = None
        first_timestamp = None
        last_timestamp = None
        message_count = 0

        def add_deep(text):
            nonlocal deep_len
            if not text or deep_len >= DEEP_TOTAL_CAP:
                return
            t = text[:DEEP_BLOCK_CAP]
            deep_texts.append(t)
            deep_len += len(t)

        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                except Exception:
                    continue
                msg_type = data.get('type')
                is_sidechain = bool(data.get('isSidechain'))
                is_meta = bool(data.get('isMeta'))

                if msg_type == 'user' and data.get('message', {}).get('role') == 'user':
                    message_count += 1
                    content = data.get('message', {}).get('content', '')

                    text_parts = []
                    if isinstance(content, str):
                        text_parts.append(content)
                    elif isinstance(content, list):
                        for c in content:
                            if not isinstance(c, dict):
                                continue
                            c_type = c.get('type')
                            if c_type == 'text':
                                text_parts.append(c.get('text', ''))
                            elif c_type == 'tool_result':
                                result_content = c.get('content', '')
                                if isinstance(result_content, str):
                                    add_deep(result_content)
                                elif isinstance(result_content, list):
                                    for rc in result_content:
                                        if isinstance(rc, dict) and rc.get('type') == 'text':
                                            add_deep(rc.get('text', ''))

                    for text_content in text_parts:
                        if not text_content:
                            continue
                        if text_content.startswith(SYSTEM_TEXT_PREFIXES):
                            continue
                        if is_meta or is_sidechain:
                            add_deep(text_content)
                            continue
                        cleaned = clean_conv_text(text_content)
                        if not cleaned:
                            continue
                        if not first_user_msg:
                            first_user_msg = cleaned[:200]
                        conv_texts.append(cleaned)

                elif msg_type == 'assistant':
                    message_count += 1
                    content = data.get('message', {}).get('content', [])
                    if isinstance(content, list):
                        for c in content:
                            if not isinstance(c, dict):
                                continue
                            c_type = c.get('type')
                            if c_type == 'text':
                                text_content = c.get('text', '')
                                if not text_content:
                                    continue
                                if is_sidechain:
                                    add_deep(text_content)
                                else:
                                    conv_texts.append(unicodedata.normalize('NFC', text_content))
                            elif c_type == 'tool_use':
                                tool_name = c.get('name', '')
                                if tool_name:
                                    add_deep(tool_name)
                                tool_input = c.get('input', {})
                                if tool_input:
                                    # ensure_ascii=False: 한글 인자가 \uXXXX로 저장돼 검색 불가하던 문제 방지
                                    input_str = json.dumps(tool_input, ensure_ascii=False) if isinstance(tool_input, dict) else str(tool_input)
                                    add_deep(input_str)
                            elif c_type == 'tool_result':
                                result_content = c.get('content', '')
                                if isinstance(result_content, str):
                                    add_deep(result_content)
                                elif isinstance(result_content, list):
                                    for rc in result_content:
                                        if isinstance(rc, dict) and rc.get('type') == 'text':
                                            add_deep(rc.get('text', ''))

                if data.get('timestamp'):
                    ts = data.get('timestamp')
                    if not first_timestamp:
                        first_timestamp = ts
                    last_timestamp = ts

        if message_count > 0:
            session_data = {
                'sessionId': session_id,
                'project': project_name,
                'projectFolder': folder_name,
                'fileName': jsonl_file.name,
                'fileSize': file_size,
                'modifiedTime': modified_time,
                'firstTimestamp': first_timestamp,
                'lastTimestamp': last_timestamp,
                'messageCount': message_count,
                'preview': first_user_msg or 'No preview available',
                'searchableContent': ' '.join(conv_texts),
                '_deepContent': ' '.join(deep_texts),
                'type': 'session'
            }
            if session_id in session_names:
                session_data['customName'] = session_names[session_id]
            return session_data
    except Exception as e:
        print(f"  Warning: Error reading {jsonl_file.name}: {e}")

    return None


def load_search_db_mtimes(claude_dir):
    """search-index.db의 key→mtime 맵. DB가 없으면 빈 dict (전체 재파싱 유도)."""
    db_path = claude_dir / 'search-index.db'
    if not db_path.exists():
        return {}
    try:
        conn = sqlite3.connect(f'file:{db_path}?mode=ro', uri=True)
        try:
            return {row[0]: row[1] for row in conn.execute('SELECT key, mtime FROM meta')}
        finally:
            conn.close()
    except Exception:
        return {}


def build_search_db(claude_dir, all_items, log):
    """search-index.db (SQLite FTS5) 생성/증분 갱신.

    - fts:  대화 텍스트. trigram 토크나이저 → 한글 부분일치 + bm25 랭킹 + snippet
    - deep: 도구 입출력·서브에이전트 텍스트 (casefold 저장, LIKE 검색용)
    - meta: 증분 갱신 북키핑 (mtime + fts rowid 매핑)
    history-server.py의 /api/search가 이 DB를 읽는다.
    """
    db_path = claude_dir / 'search-index.db'
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute('PRAGMA journal_mode=WAL')
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS meta(
                key TEXT PRIMARY KEY,
                mtime REAL,
                type TEXT,
                fts_rowid INTEGER
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(key UNINDEXED, conv, tokenize='trigram');
            CREATE TABLE IF NOT EXISTS deep(key TEXT PRIMARY KEY, text TEXT);
        """)
        cur = conn.cursor()
        existing = {row[0]: row[1] for row in
                    cur.execute('SELECT key, mtime FROM meta')}
        current_keys = set()
        upserted = 0

        # 과거 실패 런 등으로 남은 고아/중복 fts 행 정리
        # (meta가 추적하지 않는 행, 같은 key의 중복 행 모두 제거)
        cur.execute('DELETE FROM fts WHERE key NOT IN (SELECT key FROM meta)')
        cur.execute('''DELETE FROM fts WHERE rowid NOT IN
                       (SELECT max(rowid) FROM fts GROUP BY key)''')

        for item in all_items:
            key = item.get('sessionId') or item.get('historyId')
            if not key:
                continue
            if key in current_keys:
                continue  # 루트('-') 폴더 자동 복사 등으로 같은 세션이 두 폴더에 존재 가능
            current_keys.add(key)
            itype = item.get('type', 'session')
            if itype == 'session':
                mtime = float(item.get('modifiedTime') or 0)
                fresh = 'searchableContent' in item  # 이번 실행에서 파싱된 세션만
            else:
                # ghost/history는 매 실행 재구성되므로 항상 갱신
                mtime = float(item.get('lastTimestamp') if isinstance(item.get('lastTimestamp'), (int, float))
                              else item.get('timestamp') or 0)
                fresh = True

            prev = existing.get(key)
            if not fresh:
                continue  # 스캔 루프에서 DB mtime까지 확인하고 재사용한 항목
            if prev is not None and abs(prev - mtime) < 0.001:
                continue  # 내용 동일

            conv = item.get('searchableContent') or item.get('display') or ''
            deep = item.get('_deepContent') or ''

            # 기존 행 제거 후 재삽입 (key 기준 — rowid 북키핑보다 사고에 강함)
            cur.execute('DELETE FROM fts WHERE key=?', (key,))
            cur.execute('DELETE FROM deep WHERE key=?', (key,))
            cur.execute('DELETE FROM meta WHERE key=?', (key,))

            cur.execute('INSERT INTO fts(key, conv) VALUES(?,?)',
                        (key, unicodedata.normalize('NFC', conv)))
            if deep:
                cur.execute('INSERT INTO deep(key, text) VALUES(?,?)',
                            (key, unicodedata.normalize('NFC', deep).casefold()))
            cur.execute('INSERT INTO meta(key, mtime, type, fts_rowid) VALUES(?,?,?,NULL)',
                        (key, mtime, itype))
            upserted += 1

        # 삭제된 세션 정리
        stale = set(existing) - current_keys
        for key in stale:
            cur.execute('DELETE FROM fts WHERE key=?', (key,))
            cur.execute('DELETE FROM deep WHERE key=?', (key,))
            cur.execute('DELETE FROM meta WHERE key=?', (key,))

        conn.commit()
        if upserted > 200:
            # 대량 삽입 후 FTS b-tree 병합 (검색 속도 유지)
            cur.execute("INSERT INTO fts(fts) VALUES('optimize')")
            conn.commit()
        log(f"  Search DB: upserted {upserted}, removed {len(stale)} -> {db_path}")
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description='Update Claude sessions index')
    parser.add_argument('--incremental', '-i', action='store_true',
                        help='Incremental update: only scan changed files (faster)')
    parser.add_argument('--quiet', '-q', action='store_true',
                        help='Suppress progress output')
    args = parser.parse_args()

    incremental = args.incremental
    quiet = args.quiet

    def log(msg):
        if not quiet:
            print(msg)

    start_time = time.time()

    claude_dir = Path(os.path.expanduser('~/.claude'))
    projects_dir = claude_dir / 'projects'
    history_file = claude_dir / 'history.jsonl'
    names_file = claude_dir / 'session-names.json'
    index_path = claude_dir / 'sessions-index.json'

    if not projects_dir.exists():
        log("Error: Projects directory not found")
        return

    # Load custom session names
    session_names = {}
    if names_file.exists():
        try:
            with open(names_file, 'r', encoding='utf-8') as f:
                session_names = json.load(f)
        except:
            pass

    # ===== Load existing index for incremental update =====
    existing_sessions = {}  # sessionId -> session data
    existing_history = []   # history entries (not changed in incremental)

    if incremental and index_path.exists():
        try:
            with open(index_path, 'r', encoding='utf-8') as f:
                existing_index = json.load(f)
            for item in existing_index.get('items', []):
                if item.get('type') == 'session':
                    existing_sessions[item['sessionId']] = item
                elif item.get('type') == 'history':
                    existing_history.append(item)
                # Ghost items are always re-detected from history_entries; skip loading them
            log(f"Incremental mode: loaded {len(existing_sessions)} existing sessions")
        except Exception as e:
            log(f"Warning: Could not load existing index, doing full scan: {e}")
            incremental = False

    sessions = []
    history_entries = []

    # ===== 0. Auto-migrate root cwd sessions =====
    # Sessions with cwd="/" end up in the "-" folder, which can't be resumed from the home directory.
    # Automatically copy them to the *encoded home folder* so resume works from the home directory.
    # NOTE: the encoded name depends on the actual home path (Claude Code NFC-normalizes the cwd and
    #       replaces every non-alphanumeric char with '-'), so it must be computed at runtime —
    #       hardcoding one user's folder silently breaks this on every other machine.
    home_encoded = re.sub(r'[^a-zA-Z0-9]', '-',
                          unicodedata.normalize('NFC', str(Path.home())))
    root_folder = projects_dir / '-'
    home_folder = projects_dir / home_encoded
    if root_folder.is_dir():
        home_folder.mkdir(exist_ok=True)
        migrated = 0
        for src in root_folder.iterdir():
            dst = home_folder / src.name
            if not dst.exists():
                if src.is_file():
                    shutil.copy2(src, dst)
                elif src.is_dir():
                    shutil.copytree(src, dst)
                migrated += 1
        if migrated:
            log(f"Migrated {migrated} items from '-' to '{home_encoded}'")

    # ===== 1. Scan session files =====
    log("Scanning sessions...")

    # search-index.db의 mtime도 확인해야 함: JSON 인덱스만 최신이고 DB에 없는 세션은
    # 재파싱해야 DB에 검색 텍스트를 넣을 수 있다 (DB 최초 생성 시 전체 재파싱 유도)
    db_mtimes = load_search_db_mtimes(claude_dir)

    scanned_count = 0
    reused_count = 0
    new_count = 0
    updated_count = 0
    current_session_ids = set()  # Track which sessions exist on disk

    for project_folder in projects_dir.iterdir():
        if project_folder.is_dir() and not project_folder.name.startswith('.'):
            folder_name = project_folder.name
            folder_cwd = get_folder_cwd(project_folder)

            home_rel = str(Path.home()).lstrip('/')          # e.g. "Users/alice"
            home_desktop_prefix = f"{home_encoded}-Desktop-"  # e.g. "-Users-alice-Desktop-"
            home_prefix = f"{home_encoded}-"

            if folder_cwd:
                normalized = unicodedata.normalize('NFC', folder_cwd).lstrip('/')
                project_name = normalized if normalized else home_rel
            else:
                if folder_name.startswith(home_desktop_prefix):
                    folder_part = folder_name[len(home_desktop_prefix):]
                    project_name = f"{home_rel}/Desktop/{folder_part}"
                elif folder_name.startswith(home_prefix):
                    rest = folder_name[len(home_prefix):]
                    project_name = f"{home_rel}/{rest}"
                else:
                    clean_folder = folder_name[1:] if folder_name.startswith('-') else folder_name
                    project_name = clean_folder.replace('-', '/')

            for jsonl_file in project_folder.glob('*.jsonl'):
                if jsonl_file.name.startswith('agent-'):
                    continue

                session_id = jsonl_file.stem
                current_session_ids.add(session_id)
                modified_time = jsonl_file.stat().st_mtime

                # Check if we can reuse existing data (incremental mode)
                if incremental and session_id in existing_sessions:
                    existing = existing_sessions[session_id]
                    # Reuse if file hasn't been modified (JSON 인덱스와 검색 DB 양쪽 모두 최신일 때만)
                    if (abs(existing.get('modifiedTime', 0) - modified_time) < 0.001
                            and abs(db_mtimes.get(session_id, -1) - modified_time) < 0.001):
                        # Fix empty project field from previous indexing bug
                        if not existing.get('project'):
                            existing['project'] = project_name
                        # Update customName if changed
                        if session_id in session_names:
                            existing['customName'] = session_names[session_id]
                        elif 'customName' in existing:
                            del existing['customName']
                        sessions.append(existing)
                        reused_count += 1
                        continue

                # Parse session file (new or modified)
                scanned_count += 1
                session_data = parse_session_file(jsonl_file, project_name, folder_name, session_names)
                if session_data:
                    sessions.append(session_data)
                    if session_id in existing_sessions:
                        updated_count += 1
                    else:
                        new_count += 1

    # Detect deleted sessions
    deleted_count = 0
    if incremental:
        for session_id in existing_sessions:
            if session_id not in current_session_ids:
                deleted_count += 1

    log(f"  Total: {len(sessions)} sessions")
    if incremental:
        log(f"  Reused: {reused_count}, Scanned: {scanned_count} (new: {new_count}, updated: {updated_count}), Deleted: {deleted_count}")

    # ===== 2. Load history.jsonl for matching =====
    log("Loading history.jsonl...")

    if history_file.exists():
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        history_entries.append(entry)
                    except:
                        continue
            log(f"  Found {len(history_entries)} history entries")
        except Exception as e:
            log(f"  Warning: Error reading history.jsonl: {e}")

    # ===== 3. Check for orphaned history entries =====
    log("Checking for orphaned history entries...")

    # Get all unique project paths from sessions
    session_projects = set()
    for s in sessions:
        # Normalize for comparison
        proj = s['project'].lower().replace('/', '-').replace('_', '-').replace(' ', '-')
        while '--' in proj:
            proj = proj.replace('--', '-')
        session_projects.add(proj.strip('-'))

    skipped_commands = 0
    matched_count = 0
    unmatched_entries = []

    skip_commands = {'/status', '/login', '/logout', '/model', '/mcp', '/plugin',
                    '/context', '/compact', '/tasks', '/usage', '/help', '/clear',
                    '/resume', '/mco', '/cost', '/config', '/doctor', '/bug',
                    '/smart-handoff', '/init', '/version', '/memory'}

    for entry in history_entries:
        project = entry.get('project', '').lstrip('/')
        timestamp = entry.get('timestamp', 0)
        display = entry.get('display', '')

        # Skip slash commands
        if display.startswith('/') and not display.startswith('/Users'):
            cmd = display.split()[0] if display else ''
            if cmd in skip_commands:
                skipped_commands += 1
                continue

        # Normalize history project for comparison
        norm_project = project.lower().replace('/', '-').replace('_', '-').replace(' ', '-')
        while '--' in norm_project:
            norm_project = norm_project.replace('--', '-')
        norm_project = norm_project.strip('-')

        # Check if this project has any sessions
        if norm_project in session_projects:
            matched_count += 1
            continue

        # Check partial match
        matched = False
        for sp in session_projects:
            if norm_project in sp or sp in norm_project:
                matched = True
                matched_count += 1
                break

        if not matched:
            try:
                ts_iso = datetime.fromtimestamp(timestamp / 1000).isoformat()
            except:
                ts_iso = None

            unmatched_entries.append({
                'historyId': f"history-{timestamp}",
                'project': project if project else 'Unknown',
                'timestamp': timestamp,
                'timestampISO': ts_iso,
                'display': display,
                'preview': display[:200] if display else 'No preview',
                'pastedContents': entry.get('pastedContents', {}),
                'type': 'history'
            })

    log(f"  Skipped commands: {skipped_commands}")
    log(f"  Matched to sessions: {matched_count}")
    log(f"  Orphaned: {len(unmatched_entries)}")

    # ===== 3.5. Ghost session detection =====
    log("Detecting ghost sessions...")

    # Group history_entries by sessionId
    sessions_by_id = {}
    for entry in history_entries:
        sid = entry.get('sessionId')
        if not sid:
            continue
        if sid not in sessions_by_id:
            sessions_by_id[sid] = []
        sessions_by_id[sid].append(entry)

    ghost_sessions = []
    ghost_items_for_index = []  # Without messages field

    for sid, entries in sessions_by_id.items():
        # Only process sessionIds NOT on disk
        if sid in current_session_ids:
            continue

        # Filter out slash commands
        real_entries = []
        for entry in entries:
            display = entry.get('display', '')
            if display.startswith('/') and not display.startswith('/Users'):
                cmd = display.split()[0] if display else ''
                if cmd in skip_commands:
                    continue
            real_entries.append(entry)

        # Skip if all entries were commands
        if not real_entries:
            continue

        # Sort by timestamp
        real_entries.sort(key=lambda e: e.get('timestamp', 0))

        first_entry = real_entries[0]
        last_entry = real_entries[-1]
        first_ts = first_entry.get('timestamp', 0)
        last_ts = last_entry.get('timestamp', 0)

        try:
            first_ts_iso = datetime.fromtimestamp(first_ts / 1000).isoformat()
        except:
            first_ts_iso = None
        try:
            last_ts_iso = datetime.fromtimestamp(last_ts / 1000).isoformat()
        except:
            last_ts_iso = None

        # Normalize project
        project = first_entry.get('project', '').lstrip('/')

        # Build preview from first real entry
        preview = first_entry.get('display', '')[:200]

        # Build searchable content
        searchable_parts = []
        for e in real_entries:
            d = e.get('display', '')
            if d:
                searchable_parts.append(d)

        # Build messages array
        messages = []
        for e in real_entries:
            msg_ts = e.get('timestamp', 0)
            try:
                msg_ts_iso = datetime.fromtimestamp(msg_ts / 1000).isoformat()
            except:
                msg_ts_iso = None
            messages.append({
                'display': e.get('display', ''),
                'timestamp': msg_ts,
                'timestampISO': msg_ts_iso,
            })

        ghost_entry = {
            'sessionId': sid,
            'project': project if project else 'Unknown',
            'firstTimestamp': first_ts,
            'firstTimestampISO': first_ts_iso,
            'lastTimestamp': last_ts,
            'lastTimestampISO': last_ts_iso,
            'messageCount': len(real_entries),
            'preview': preview or 'No preview available',
            'searchableContent': ' '.join(searchable_parts),
            'messages': messages,
            'type': 'ghost',
        }
        ghost_sessions.append(ghost_entry)

        # Index entry: no messages field
        ghost_index_entry = {k: v for k, v in ghost_entry.items() if k != 'messages'}
        ghost_items_for_index.append(ghost_index_entry)

    # Save ghost-sessions.json (with messages embedded)
    ghost_path = claude_dir / 'ghost-sessions.json'
    atomic_write_json(ghost_path, {
        'generatedAt': datetime.now().isoformat(),
        'totalGhostSessions': len(ghost_sessions),
        'items': ghost_sessions,
    }, ensure_ascii=False, indent=2)

    log(f"  Ghost sessions: {len(ghost_sessions)}")

    # ===== 4. Combine and sort =====
    all_items = sessions + unmatched_entries + ghost_items_for_index

    def get_sort_key(item):
        if item['type'] == 'session':
            # Use lastTimestamp (actual conversation time), fallback to modifiedTime
            if item.get('lastTimestamp'):
                from datetime import datetime
                try:
                    dt = datetime.fromisoformat(item['lastTimestamp'].replace('Z', '+00:00'))
                    return dt.timestamp() * 1000
                except:
                    pass
            return item.get('modifiedTime', 0) * 1000
        elif item['type'] == 'ghost':
            return item.get('lastTimestamp', 0)
        else:
            return item.get('timestamp', 0)

    all_items.sort(key=get_sort_key, reverse=True)

    # ===== 4.4 Build SQLite FTS5 search DB (/api/search 용) =====
    # searchableContent/_deepContent가 아직 item에 붙어있는 시점에 실행해야 함
    try:
        build_search_db(claude_dir, all_items, log)
    except Exception as e:
        log(f"  Warning: search DB build failed: {e}")

    # ===== 4.5 Split out searchableContent into a separate search index =====
    # sessions-index.json(목록용)은 searchableContent를 빼서 경량화하고,
    # 검색용 텍스트는 search-index.json으로 분리한다.
    # (브라우저가 목록을 띄울 때 수백MB JSON을 파싱하지 않도록 — 목록 즉시 로드)
    search_index_path = claude_dir / 'search-index.json'
    # incremental 모드 등으로 일부 항목에 searchableContent가 없을 수 있으므로
    # 기존 search-index.json을 읽어 재사용 세션의 검색텍스트를 보존한다.
    existing_search = {}
    if search_index_path.exists():
        try:
            with open(search_index_path, 'r', encoding='utf-8') as f:
                existing_search = json.load(f).get('items', {})
        except Exception:
            existing_search = {}

    search_index = {}
    for item in all_items:
        key = item.get('sessionId') or item.get('historyId')
        item.pop('_deepContent', None)  # deep 텍스트는 DB 전용, JSON에는 싣지 않음
        sc = item.pop('searchableContent', None)  # 원본 dict에서 제거하면서 추출
        if sc:
            if key:
                search_index[key] = sc
        elif key and key in existing_search:
            search_index[key] = existing_search[key]  # 기존 검색텍스트 유지
    atomic_write_json(search_index_path, {
        'generatedAt': datetime.now().isoformat(),
        'count': len(search_index),
        'items': search_index
    }, ensure_ascii=False)  # indent 생략: 크기/속도 최적화
    log(f"  Search index entries: {len(search_index)} -> {search_index_path}")

    # ===== 5. Save index (lightweight: searchableContent 제외) =====
    index_path = claude_dir / 'sessions-index.json'
    atomic_write_json(index_path, {
        'generatedAt': datetime.now().isoformat(),
        'totalSessions': len(sessions),
        'totalHistoryEntries': len(history_entries),
        'unmatchedHistoryEntries': len(unmatched_entries),
        'totalGhostSessions': len(ghost_sessions),
        'items': all_items
    }, ensure_ascii=False, indent=2)

    elapsed = time.time() - start_time
    log(f"\nDone in {elapsed:.1f}s!")
    log(f"  Sessions: {len(sessions)}")
    log(f"  Orphaned history: {len(unmatched_entries)}")
    log(f"  Ghost sessions: {len(ghost_sessions)}")
    log(f"  Total items: {len(all_items)}")
    log(f"Index saved to: {index_path}")

    # ===== 6. Save session-previews.json (lightweight cache for statusline) =====
    previews = {}
    for session in sessions:
        session_id = session.get('sessionId')
        preview = session.get('preview', '')
        if session_id and preview:
            # 앞 30자만 추출, 줄바꿈 제거
            short_preview = preview[:30].replace('\n', ' ').strip()
            if len(preview) > 30:
                short_preview += '...'
            previews[session_id] = short_preview

    previews_path = claude_dir / 'session-previews.json'
    atomic_write_json(previews_path, previews, ensure_ascii=False, indent=2)
    log(f"Previews saved to: {previews_path}")

    # Show unique projects
    projects = set(s['project'] for s in sessions)
    log(f"\nUnique projects: {len(projects)}")

if __name__ == '__main__':
    main()
