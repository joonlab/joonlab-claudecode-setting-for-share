#!/usr/bin/env python3
"""
FastAPI server for Claude History Viewer.
Serves static files and provides API endpoints for tag/rename/delete operations.

Usage:
    cd ~/.claude && python3 history-server.py
    # or with custom host/port:
    cd ~/.claude && python3 history-server.py --host 0.0.0.0 --port 8080
"""

import json
import argparse
import asyncio
import math
import os
import re
import shlex
import shutil
import sqlite3
import struct
import subprocess
import sys
import unicodedata
import urllib.request
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, Response, RedirectResponse
import time
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uvicorn

app = FastAPI(title="Claude History Viewer API")

# CORS 설정 (로컬 개발용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 실시간으로 자라나는 세션 파일(.jsonl)과 뷰어 HTML은 항상 재검증하도록 강제.
# Cache-Control 미설정 시 브라우저 휴리스틱 캐싱이 오래된 응답을 재검증 없이 반환해,
# 진행 중인 대형 세션의 상세뷰가 옛 시점에서 끊기는(최신 대화 누락) 버그가 발생한다.
# no-cache = 저장은 하되 사용 전 항상 조건부 재검증 → 변경 없으면 304(가벼움), 자랐으면 최신 200.
@app.middleware("http")
async def add_revalidate_headers(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if (path.startswith('/projects')
            or path.endswith('.html')
            or path == '/'
            or path.endswith('sessions-index.json')
            or path.endswith('search-index.json')
            or path.endswith('ghost-sessions.json')):
        response.headers['Cache-Control'] = 'no-cache'
    return response


# 파일 경로
CLAUDE_DIR = Path.home() / '.claude'
TAGS_FILE = CLAUDE_DIR / 'session-tags.json'
NAMES_FILE = CLAUDE_DIR / 'session-names.json'
DESCRIPTIONS_FILE = CLAUDE_DIR / 'session-descriptions.json'
UPDATE_INDEX_SCRIPT = CLAUDE_DIR / 'update-index.py'

# Pydantic 모델
class AddTagsRequest(BaseModel):
    session_id: str
    tags: str  # 쉼표로 구분된 태그 문자열

class RemoveTagRequest(BaseModel):
    session_id: str
    tag: str

class TagsResponse(BaseModel):
    session_id: str
    tags: List[str]
    added: Optional[List[str]] = None
    skipped: Optional[List[str]] = None
    removed: Optional[str] = None

class RenameRequest(BaseModel):
    session_id: str
    name: Optional[str] = None  # None이면 이름 삭제

class RenameResponse(BaseModel):
    session_id: str
    name: Optional[str] = None
    action: str  # 'renamed' or 'removed'

class DescriptionRequest(BaseModel):
    session_id: str
    description: Optional[str] = None  # None이면 설명 삭제

class DescriptionResponse(BaseModel):
    session_id: str
    description: Optional[str] = None
    action: str  # 'updated' or 'removed'

class DeleteRequest(BaseModel):
    session_id: str
    project_folder: str
    file_name: str

class DeleteResponse(BaseModel):
    session_id: str
    deleted: bool
    file_path: str

class ResumeRequest(BaseModel):
    session_id: str
    project_path: str  # 프로젝트 경로 (cwd)
    skip_permissions: bool = False
    open_in: str = "tab"  # "tab" or "window"

class ResumeResponse(BaseModel):
    session_id: str
    success: bool
    open_in: str

class DownloadRequest(BaseModel):
    content: str
    filename: str

class SetTagsRequest(BaseModel):
    session_id: str
    tags: List[str]  # 전체 태그 목록으로 교체

class SetTagsResponse(BaseModel):
    session_id: str
    tags: List[str]
    action: str  # 'updated' or 'cleared'

# 헬퍼 함수
def load_tags() -> dict:
    """session-tags.json 로드"""
    if TAGS_FILE.exists():
        with open(TAGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_tags(tags: dict):
    """session-tags.json 저장"""
    with open(TAGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(tags, f, indent=2, ensure_ascii=False)

def load_names() -> dict:
    """session-names.json 로드"""
    if NAMES_FILE.exists():
        with open(NAMES_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_names(names: dict):
    """session-names.json 저장"""
    with open(NAMES_FILE, 'w', encoding='utf-8') as f:
        json.dump(names, f, indent=2, ensure_ascii=False)

def load_descriptions() -> dict:
    """session-descriptions.json 로드"""
    if DESCRIPTIONS_FILE.exists():
        with open(DESCRIPTIONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_descriptions(descriptions: dict):
    """session-descriptions.json 저장"""
    with open(DESCRIPTIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(descriptions, f, indent=2, ensure_ascii=False)

def run_update_index():
    """update-index.py 실행 (동기)"""
    if UPDATE_INDEX_SCRIPT.exists():
        result = subprocess.run(
            [sys.executable, str(UPDATE_INDEX_SCRIPT)],
            cwd=str(CLAUDE_DIR),
            capture_output=True,
            text=True
        )
        return result.returncode == 0
    return False

async def run_update_index_async(incremental=False):
    """update-index.py 비동기 실행 (백그라운드)

    Args:
        incremental: True면 변경된 파일만 스캔 (빠름), False면 전체 스캔
    """
    if UPDATE_INDEX_SCRIPT.exists():
        cmd = [sys.executable, str(UPDATE_INDEX_SCRIPT)]
        if incremental:
            cmd.append('--incremental')
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(CLAUDE_DIR),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await proc.wait()
        return proc.returncode == 0
    return False

# API 엔드포인트
@app.get("/api/tags")
async def get_all_tags():
    """모든 세션의 태그 조회"""
    return load_tags()

@app.get("/api/tags/{session_id}")
async def get_session_tags(session_id: str):
    """특정 세션의 태그 조회"""
    all_tags = load_tags()
    return {"session_id": session_id, "tags": all_tags.get(session_id, [])}

@app.post("/api/tags/add")
async def add_tags(request: AddTagsRequest):
    """태그 추가 (쉼표로 구분된 여러 태그 지원)"""
    all_tags = load_tags()
    session_tags = all_tags.get(request.session_id, [])

    # 쉼표로 구분된 태그 파싱
    tags_to_add = [t.strip() for t in request.tags.split(',') if t.strip()]

    added = []
    skipped = []

    for tag in tags_to_add:
        if tag == 'named':
            skipped.append(tag)
            continue
        if tag not in session_tags:
            session_tags.append(tag)
            added.append(tag)
        else:
            skipped.append(tag)

    if added:
        all_tags[request.session_id] = session_tags
        save_tags(all_tags)

    return TagsResponse(
        session_id=request.session_id,
        tags=session_tags,
        added=added,
        skipped=skipped
    )

@app.post("/api/tags/remove")
async def remove_tag(request: RemoveTagRequest):
    """태그 삭제"""
    if request.tag == 'named':
        raise HTTPException(status_code=400, detail="'named' 태그는 자동 태그이므로 삭제할 수 없습니다.")

    all_tags = load_tags()
    session_tags = all_tags.get(request.session_id, [])

    if request.tag not in session_tags:
        raise HTTPException(status_code=404, detail=f"태그 '{request.tag}'를 찾을 수 없습니다.")

    session_tags.remove(request.tag)

    if session_tags:
        all_tags[request.session_id] = session_tags
    else:
        if request.session_id in all_tags:
            del all_tags[request.session_id]

    save_tags(all_tags)

    return TagsResponse(
        session_id=request.session_id,
        tags=session_tags,
        removed=request.tag
    )

@app.post("/api/tags")
async def set_tags(request: SetTagsRequest):
    """태그 전체 교체 (모달에서 사용)"""
    all_tags = load_tags()

    # 'named' 태그는 자동 태그이므로 제외
    clean_tags = [t.strip().lower() for t in request.tags if t.strip() and t.strip().lower() != 'named']
    # 중복 제거하면서 순서 유지
    seen = set()
    unique_tags = []
    for tag in clean_tags:
        if tag not in seen:
            seen.add(tag)
            unique_tags.append(tag)

    if unique_tags:
        all_tags[request.session_id] = unique_tags
        action = 'updated'
    else:
        if request.session_id in all_tags:
            del all_tags[request.session_id]
        action = 'cleared'

    save_tags(all_tags)

    return SetTagsResponse(
        session_id=request.session_id,
        tags=unique_tags,
        action=action
    )

# Rename API 엔드포인트
@app.get("/api/names")
async def get_all_names():
    """모든 세션의 이름 조회"""
    return load_names()

@app.get("/api/names/{session_id}")
async def get_session_name(session_id: str):
    """특정 세션의 이름 조회"""
    all_names = load_names()
    return {"session_id": session_id, "name": all_names.get(session_id)}

@app.post("/api/rename")
async def rename_session(request: RenameRequest):
    """세션 이름 변경 또는 삭제"""
    all_names = load_names()

    if request.name is None or request.name.strip() == '':
        # 이름 삭제
        if request.session_id in all_names:
            del all_names[request.session_id]
        save_names(all_names)
        # run_update_index() 제거: 이름/태그 변경은 별도 JSON 파일에 저장되므로 인덱스 업데이트 불필요
        return RenameResponse(
            session_id=request.session_id,
            name=None,
            action='removed'
        )
    else:
        # 이름 변경
        all_names[request.session_id] = request.name.strip()
        save_names(all_names)
        # run_update_index() 제거: 이름/태그 변경은 별도 JSON 파일에 저장되므로 인덱스 업데이트 불필요
        return RenameResponse(
            session_id=request.session_id,
            name=request.name.strip(),
            action='renamed'
        )

# Description API 엔드포인트
@app.get("/api/descriptions")
async def get_all_descriptions():
    """모든 세션의 설명 조회"""
    return load_descriptions()

@app.get("/api/descriptions/{session_id}")
async def get_session_description(session_id: str):
    """특정 세션의 설명 조회"""
    all_descriptions = load_descriptions()
    return {"session_id": session_id, "description": all_descriptions.get(session_id)}

@app.post("/api/description")
async def update_description(request: DescriptionRequest):
    """세션 설명 변경 또는 삭제"""
    all_descriptions = load_descriptions()

    if request.description is None or request.description.strip() == '':
        # 설명 삭제
        if request.session_id in all_descriptions:
            del all_descriptions[request.session_id]
        save_descriptions(all_descriptions)
        return DescriptionResponse(
            session_id=request.session_id,
            description=None,
            action='removed'
        )
    else:
        # 설명 변경
        all_descriptions[request.session_id] = request.description.strip()
        save_descriptions(all_descriptions)
        return DescriptionResponse(
            session_id=request.session_id,
            description=request.description.strip(),
            action='updated'
        )

# Index 업데이트 API
@app.post("/api/update-index")
async def update_index(full: bool = False):
    """sessions-index.json 업데이트 (비동기 - 백그라운드 실행)

    Args:
        full: True면 전체 스캔, False면 증분 업데이트 (기본값)
    """
    # 백그라운드에서 실행하고 즉시 응답
    asyncio.create_task(run_update_index_async(incremental=not full))
    mode = "full" if full else "incremental"
    return {"status": "started", "message": f"Index update started in background ({mode} mode)"}

# Delete API 엔드포인트
@app.post("/api/delete")
async def delete_session(request: DeleteRequest):
    """세션 파일 삭제"""
    # 보안: project_folder와 file_name에 경로 탐색 문자가 없는지 확인
    if '..' in request.project_folder or '..' in request.file_name:
        raise HTTPException(status_code=400, detail="Invalid path")
    if '/' in request.file_name or '\\' in request.file_name:
        raise HTTPException(status_code=400, detail="Invalid file name")

    # 파일 경로 구성
    file_path = CLAUDE_DIR / 'projects' / request.project_folder / request.file_name

    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Session file not found: {request.file_name}")

    # 파일이 projects 폴더 내에 있는지 확인 (보안)
    try:
        file_path.resolve().relative_to((CLAUDE_DIR / 'projects').resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file path")

    # 파일 삭제
    try:
        file_path.unlink()

        # 관련 태그 삭제
        all_tags = load_tags()
        if request.session_id in all_tags:
            del all_tags[request.session_id]
            save_tags(all_tags)

        # 관련 이름 삭제
        all_names = load_names()
        if request.session_id in all_names:
            del all_names[request.session_id]
            save_names(all_names)

        # 관련 설명 삭제
        all_descriptions = load_descriptions()
        if request.session_id in all_descriptions:
            del all_descriptions[request.session_id]
            save_descriptions(all_descriptions)

        # 인덱스 업데이트 (비동기 - 응답 지연 방지)
        asyncio.create_task(run_update_index_async())

        return DeleteResponse(
            session_id=request.session_id,
            deleted=True,
            file_path=str(file_path)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete: {str(e)}")

# Resume API 엔드포인트
# ===== cmux 제어 (Resume용) =====
CMUX_BIN = '/Applications/cmux.app/Contents/Resources/bin/cmux'


def _cmux_env():
    """cmux CLI 호출용 env.

    서버가 cmux 터미널에서 기동된 경우 CMUX_*/GHOSTTY_* 변수가 상속돼
    caller 서피스 바인딩이나 '내부 프로세스' 오판정을 일으킬 수 있어 제거한다.
    소켓 인증(password 모드)은 CLI가 Settings 저장 비밀번호를 자동 사용.
    """
    return {k: v for k, v in os.environ.items()
            if not k.startswith(('CMUX_', 'GHOSTTY_'))}


def _run_cmux(args, timeout=15):
    """cmux CLI 실행. 실패 시 HTTPException으로 사유를 프론트에 전달."""
    if not Path(CMUX_BIN).exists():
        raise HTTPException(status_code=500, detail="cmux CLI not found — cmux 앱이 설치되어 있나요?")
    try:
        result = subprocess.run([CMUX_BIN] + args, capture_output=True, text=True,
                                timeout=timeout, env=_cmux_env())
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail=f"cmux {args[0]} timed out")
    if result.returncode != 0:
        msg = (result.stderr or result.stdout or '').strip()[:300]
        raise HTTPException(status_code=500, detail=f"cmux {args[0]} failed: {msg}")
    return result.stdout.strip()


@app.post("/api/resume")
async def resume_session(request: ResumeRequest):
    """세션 재개: cmux(새 워크스페이스/활성 워크스페이스 새 탭) 또는 iTerm2(레거시)"""
    # claude 명령어 구성
    if request.skip_permissions:
        claude_cmd = f"claude --resume {request.session_id} --dangerously-skip-permissions"
    else:
        claude_cmd = f"claude --resume {request.session_id}"

    # 프로젝트 경로로 이동 후 claude 실행
    full_cmd = f"cd {request.project_path} && {claude_cmd}"

    # ===== cmux 분기 =====
    if request.open_in in ("cmux_new_workspace", "cmux_active_tab"):
        # 경로에 공백/한글이 있어도 안전하도록 shell 인용
        cmux_cmd = f"cd {shlex.quote(request.project_path)} && {claude_cmd}"

        if request.open_in == "cmux_new_workspace":
            ws_name = Path(request.project_path).name or 'claude-resume'
            _run_cmux(['new-workspace', '--name', f"▶ {ws_name}",
                       '--cwd', request.project_path,
                       '--command', cmux_cmd, '--focus', 'true'])
        else:
            # UI에서 현재 선택된 워크스페이스에 새 탭(터미널 서피스) 생성 후 명령 주입.
            # 순서 중요: 비포커스 생성 → respawn-pane --command(원자적, cmux가 셸 준비 대기)
            # → 마지막에 포커스. send 키 시뮬레이션은 사용자 타이핑과 섞이는 사고가 있어 금지.
            ws = _run_cmux(['current-workspace'])  # 예: "workspace:83"
            if not re.fullmatch(r'workspace:\d+', ws):
                raise HTTPException(status_code=500,
                                    detail=f"cmux current-workspace: unexpected output: {ws[:100]}")
            out = _run_cmux(['new-surface', '--type', 'terminal',
                             '--workspace', ws, '--focus', 'false'])
            m = re.search(r'surface:\d+', out)
            if not m:
                raise HTTPException(status_code=500,
                                    detail=f"cmux new-surface: unexpected output: {out[:200]}")
            surf = m.group(0)
            _run_cmux(['respawn-pane', '--workspace', ws, '--surface', surf,
                       '--command', cmux_cmd])
            _run_cmux(['focus-panel', '--panel', surf, '--workspace', ws])

        return ResumeResponse(
            session_id=request.session_id,
            success=True,
            open_in=request.open_in
        )

    # ===== iTerm2 분기 (레거시) =====
    # AppleScript 구성 (원본 구조 유지)
    if request.open_in == "window":
        applescript = f'''
        tell application "iTerm2"
            create window with default profile
            tell current session of current window
                write text "{full_cmd}"
            end tell
            activate
        end tell
        '''
    else:  # tab
        applescript = f'''
        tell application "iTerm2"
            tell current window
                create tab with default profile
                tell current session
                    write text "{full_cmd}"
                end tell
            end tell
            activate
        end tell
        '''

    try:
        # NSAppleScript: Python 프로세스 내에서 직접 실행
        # (subprocess osascript는 pm2 데몬 컨텍스트에서 TCC 권한 부족)
        from Foundation import NSAppleScript
        script = NSAppleScript.alloc().initWithSource_(applescript)
        result, error = script.executeAndReturnError_(None)

        if error:
            error_msg = error.get('NSAppleScriptErrorMessage', str(error))
            raise HTTPException(status_code=500, detail=f"AppleScript failed: {error_msg}")

        return ResumeResponse(
            session_id=request.session_id,
            success=True,
            open_in=request.open_in
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to open iTerm2: {str(e)}")

# Download API 엔드포인트 (JSON)
@app.post("/api/download")
async def download_file(request: DownloadRequest):
    """마크다운 파일 다운로드"""
    # 파일명에서 위험 문자 제거
    safe_filename = request.filename.replace('/', '_').replace('\\', '_')
    if not safe_filename.endswith('.md'):
        safe_filename += '.md'

    # RFC 5987 방식으로 파일명 인코딩 (한글 파일명 지원)
    from urllib.parse import quote
    encoded_filename = quote(safe_filename)

    return Response(
        content=request.content.encode('utf-8'),
        media_type='application/octet-stream',
        headers={
            'Content-Disposition': f"attachment; filename*=UTF-8''{encoded_filename}",
            'Content-Length': str(len(request.content.encode('utf-8')))
        }
    )

# 정적 파일 서빙 (history-viewer.html 등) - 캐시 방지 헤더 추가
@app.get("/")
async def root():
    # Arc 등 일부 브라우저가 루트 URL의 옛 페이지를 메모리 스냅샷/캐시로 복원하는 문제 방지:
    # 매 요청마다 캐시버스터 쿼리(?v=<epoch>)를 붙여 history-viewer.html로 리다이렉트한다.
    # 어떤 호스트명(localhost / joonlab-m5-max / tailscale)으로 루트에 와도 항상 새 HTML을 받는다.
    return RedirectResponse(
        url=f"/history-viewer.html?v={int(time.time())}",
        status_code=307,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )

@app.get("/history-viewer.html")
async def history_viewer():
    return FileResponse(
        CLAUDE_DIR / 'history-viewer.html',
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )

# sessions-index.json 서빙
@app.get("/sessions-index.json")
async def sessions_index():
    index_file = CLAUDE_DIR / 'sessions-index.json'
    if index_file.exists():
        return FileResponse(
            index_file,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="sessions-index.json not found")

# ===== 검색 API (SQLite FTS5) =====
# update-index.py가 생성하는 search-index.db를 읽는다.
#   fts:  대화 텍스트 (trigram → 한글 부분일치, bm25 랭킹, snippet)
#   deep: 도구 입출력·서브에이전트 텍스트 (casefold 저장, LIKE 검색)
SEARCH_DB = CLAUDE_DIR / 'search-index.db'
SNIP_OPEN, SNIP_CLOSE = '⟪', '⟫'  # ⟪ ⟫ — 프론트에서 <mark>로 치환


def _like_escape(term: str) -> str:
    return term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def _python_snippet(text: str, term: str, width: int = 80) -> str:
    idx = text.casefold().find(term.casefold())
    if idx < 0:
        return text[:width * 2].strip()
    start = max(0, idx - width)
    end = min(len(text), idx + len(term) + width)
    prefix = '…' if start > 0 else ''
    suffix = '…' if end < len(text) else ''
    marked = (text[start:idx] + SNIP_OPEN + text[idx:idx + len(term)]
              + SNIP_CLOSE + text[idx + len(term):end])
    return (prefix + marked + suffix).replace('\n', ' ')


# ===== 시맨틱 / 하이브리드 검색 (build-semantic-index.py가 만든 semantic-index.db) =====
# 큐레이션(이름 있는) 세션만 gemini-embedding-001(768d)로 임베딩. 렉시컬(FTS5)은 전체 세션 유지.
SEM_DB = CLAUDE_DIR / 'semantic-index.db'
EMBED_MODEL = 'gemini-embedding-001'
EMBED_DIM = 768
_sem_cache: dict = {'mtime': None, 'rows': None}   # rows: list[(key, text, vec_tuple)]
_qvec_cache: dict = {}                             # query(normalized) -> vec list


def _sem_api_key():
    k = os.environ.get('GEMINI_PAID_API_KEY')
    if k:
        return k
    try:
        return subprocess.check_output(
            ['security', 'find-generic-password', '-s', 'GEMINI_PAID_API_KEY', '-w'],
            stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def _sem_available() -> bool:
    return SEM_DB.exists() and _sem_api_key() is not None


def _embed_query(text: str, key: str):
    """쿼리 임베딩(RETRIEVAL_QUERY, L2정규화). 프로세스 내 캐시로 재임베딩 방지."""
    text = text[:8000]
    if text in _qvec_cache:
        return _qvec_cache[text]
    body = json.dumps({'requests': [{
        'model': f'models/{EMBED_MODEL}',
        'content': {'parts': [{'text': text}]},
        'taskType': 'RETRIEVAL_QUERY',
        'outputDimensionality': EMBED_DIM}]}).encode()
    url = (f'https://generativelanguage.googleapis.com/v1beta/models/'
           f'{EMBED_MODEL}:batchEmbedContents?key={key}')
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    v = data['embeddings'][0]['values']
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    v = [x / n for x in v]
    if len(_qvec_cache) < 256:
        _qvec_cache[text] = v
    return v


def _load_sem_rows():
    """semantic-index.db의 (key, text, vec) 전체를 mtime 기반 캐시로 로드."""
    try:
        mtime = SEM_DB.stat().st_mtime
    except OSError:
        return []
    if _sem_cache['mtime'] == mtime and _sem_cache['rows'] is not None:
        return _sem_cache['rows']
    rows = []
    conn = sqlite3.connect(f'file:{SEM_DB}?mode=ro', uri=True)
    try:
        for key, text, vec in conn.execute(
                'SELECT c.key, c.text, e.vec FROM sem_chunks c '
                'JOIN sem_embeddings e ON e.chunk_id = c.id'):
            rows.append((key, text, struct.unpack(f'{len(vec) // 4}f', vec)))
    finally:
        conn.close()
    _sem_cache['mtime'] = mtime
    _sem_cache['rows'] = rows
    return rows


def _semantic_rank(qv, limit):
    """쿼리 벡터로 세션별 최고 청크 코사인 → 랭크 리스트[{key, snippet, score}]."""
    rows = _load_sem_rows()
    best = {}   # key -> (score, snippet)
    for key, text, vec in rows:
        s = 0.0
        for a, b in zip(qv, vec):
            s += a * b
        cur = best.get(key)
        if cur is None or s > cur[0]:
            snip = re.sub(r'\s+', ' ', text.split('\n', 1)[-1]).strip()[:180]
            best[key] = (s, snip)
    ranked = sorted(best.items(), key=lambda kv: -kv[1][0])[:limit]
    return [{'key': k, 'snippet': sn, 'score': round(sc, 4)} for k, (sc, sn) in ranked]


def _keyword_content(conn, terms, limit):
    """대화 텍스트(fts) 키워드 AND 검색 → [{key, snippet}] (bm25 랭크 순)."""
    results = []
    long_terms = [t for t in terms if len(t) >= 3]
    short_terms = [t for t in terms if len(t) < 3]
    if long_terms:
        match_expr = ' AND '.join('"' + t.replace('"', '""') + '"' for t in long_terms)
        if short_terms:
            sql = (f"SELECT key, snippet(fts, 1, '{SNIP_OPEN}', '{SNIP_CLOSE}', '…', 16), conv "
                   f"FROM fts WHERE fts MATCH ? ORDER BY rank")
            for key, snip, conv in conn.execute(sql, (match_expr,)):
                cf = conv.casefold()
                if all(t.casefold() in cf for t in short_terms):
                    results.append({"key": key, "snippet": (snip or '').replace('\n', ' ')})
                    if len(results) >= limit:
                        break
        else:
            sql = (f"SELECT key, snippet(fts, 1, '{SNIP_OPEN}', '{SNIP_CLOSE}', '…', 16) "
                   f"FROM fts WHERE fts MATCH ? ORDER BY rank LIMIT ?")
            for key, snip in conn.execute(sql, (match_expr, limit)):
                results.append({"key": key, "snippet": (snip or '').replace('\n', ' ')})
    else:
        # 전부 3글자 미만: FTS 사용 불가 → 전체 스캔 (정화된 대화 텍스트 수십MB 수준)
        for key, conv in conn.execute('SELECT key, conv FROM fts'):
            cf = conv.casefold()
            if all(t.casefold() in cf for t in terms):
                results.append({"key": key, "snippet": _python_snippet(conv, terms[0])})
                if len(results) >= limit:
                    break
    return results


# 시맨틱 관련도 컷 (실측 기반: 관련 세션은 0.68+, 완전 무관 질의는 최고점도 0.61 미만)
SEM_ABS_FLOOR = 0.62    # 최고점조차 이 밑이면 '관련 세션 없음' → 0건
SEM_REL_MARGIN = 0.08   # 최고점 대비 이만큼 벌어지면 컷(관련 클러스터만)
SEM_MAX_RESULTS = 25    # 상한 backstop


def _relevant_semantic(sem):
    """상대+절대 컷으로 '관련 있는 것만' 남긴다. 무관 질의는 빈 리스트(전부 재정렬 방지)."""
    if not sem:
        return []
    top = sem[0].get('score', 0)
    cutoff = max(SEM_ABS_FLOOR, top - SEM_REL_MARGIN)
    return [r for r in sem if r.get('score', 0) >= cutoff][:SEM_MAX_RESULTS]


def _rrf_fuse(kw, sem, limit, k=60):
    """RRF(1/(k+rank))로 키워드·시맨틱 랭크 융합. 스니펫은 시맨틱 우선, 시맨틱 점수도 실어줌."""
    score, snip, semscore = {}, {}, {}
    for r, item in enumerate(kw):
        key = item['key']
        score[key] = score.get(key, 0.0) + 1.0 / (k + r)
        snip.setdefault(key, item['snippet'])
    for r, item in enumerate(sem):
        key = item['key']
        score[key] = score.get(key, 0.0) + 1.0 / (k + r)
        snip[key] = item['snippet']   # 시맨틱 스니펫 우선
        semscore[key] = item.get('score')
    order = sorted(score, key=lambda kk: -score[kk])[:limit]
    return [{"key": kk, "snippet": snip.get(kk, ''), "score": semscore.get(kk)} for kk in order]


@app.get("/api/search")
def api_search(q: str, scope: str = 'content', mode: str = 'keyword', limit: int = 500):
    """대화 텍스트 검색. scope=content|deep, mode=keyword|semantic|hybrid.

    - content: 사용자 입력 + Claude 답변만 (도구 텍스트 제외 — 기본).
    - deep: 도구 입출력·서브에이전트 포함 (casefold LIKE).
    - mode(content 한정): keyword(FTS5 trigram·bm25) | semantic(임베딩 코사인) |
      hybrid(RRF 융합). 시맨틱 인덱스/키 부재·임베딩 실패 시 keyword로 자동 강등
      (응답 semanticAvailable=false, downgraded=true).
    trigram FTS는 3글자 미만 토큰을 매칭하지 못하므로 짧은 키워드는 전체스캔 폴백.
    """
    q = unicodedata.normalize('NFC', (q or '')).strip()
    if not q:
        return {"query": q, "scope": scope, "mode": mode, "count": 0, "results": [],
                "semanticAvailable": _sem_available()}
    if not SEARCH_DB.exists():
        raise HTTPException(status_code=503,
                            detail="search-index.db not found — run update-index.py first")
    terms = q.split()
    limit = max(1, min(limit, 2000))

    # deep 스코프: 도구 텍스트 LIKE 검색 (mode 무관)
    if scope == 'deep':
        results = []
        conn = sqlite3.connect(f'file:{SEARCH_DB}?mode=ro', uri=True)
        try:
            where = ' AND '.join(["text LIKE ? ESCAPE '\\'"] * len(terms))
            params = [f'%{_like_escape(t.casefold())}%' for t in terms]
            first_cf = terms[0].casefold()
            sql = (f"SELECT key, substr(text, max(1, instr(text, ?) - 60), 200) "
                   f"FROM deep WHERE {where} LIMIT ?")
            for key, snip in conn.execute(sql, [first_cf] + params + [limit]):
                results.append({"key": key, "snippet": (snip or '').replace('\n', ' ')})
        finally:
            conn.close()
        return {"query": q, "scope": scope, "mode": "keyword", "count": len(results),
                "results": results, "semanticAvailable": _sem_available()}

    # content 스코프: 키워드 랭크 먼저 확보 (하이브리드 융합용으로도 필요)
    conn = sqlite3.connect(f'file:{SEARCH_DB}?mode=ro', uri=True)
    try:
        kw = _keyword_content(conn, terms, limit)
    finally:
        conn.close()

    if mode == 'keyword':
        return {"query": q, "scope": scope, "mode": "keyword", "count": len(kw),
                "results": kw, "semanticAvailable": _sem_available()}

    # semantic / hybrid — 인덱스·키 없거나 임베딩 실패 시 keyword로 강등
    key = _sem_api_key()
    if not SEM_DB.exists() or not key:
        return {"query": q, "scope": scope, "mode": "keyword", "count": len(kw),
                "results": kw, "semanticAvailable": False, "downgraded": True}
    try:
        qv = _embed_query(q, key)
        sem = _semantic_rank(qv, limit)
    except Exception as e:
        return {"query": q, "scope": scope, "mode": "keyword", "count": len(kw),
                "results": kw, "semanticAvailable": False, "downgraded": True,
                "error": str(e)[:200]}

    rel = _relevant_semantic(sem)   # 관련도 컷 적용된 시맨틱 결과(무관 질의면 빈 리스트)
    if mode == 'semantic':
        results = rel[:limit]
    else:  # hybrid: 키워드 매칭(전 세션 정밀) + 관련 시맨틱(큐레이션)만 융합
        results = _rrf_fuse(kw, rel, limit)
    return {"query": q, "scope": scope, "mode": mode, "count": len(results),
            "results": results, "semanticAvailable": True}


# ===== 시맨틱 인덱스 빌드 (뷰어의 '의미 인덱스 갱신' 버튼) =====
BUILD_SEM_SCRIPT = CLAUDE_DIR / 'build-semantic-index.py'


@app.get("/api/semantic-status")
def semantic_status():
    """시맨틱 인덱스 커버리지 조회(빌드 없이). 뷰어 버튼 라벨/툴팁용."""
    if not BUILD_SEM_SCRIPT.exists():
        return {"available": False, "status": "build-semantic-index.py 없음"}
    try:
        r = subprocess.run([sys.executable, str(BUILD_SEM_SCRIPT), '--status'],
                           cwd=str(CLAUDE_DIR), capture_output=True, text=True, timeout=30)
        return {"available": _sem_available(), "status": (r.stdout or '').strip()}
    except Exception as e:
        return {"available": False, "status": f"조회 실패: {str(e)[:150]}"}


@app.post("/api/build-semantic-index")
def build_semantic_index(full: bool = False):
    """build-semantic-index.py를 실행해 이름 있는 세션을 임베딩(증분/--full).

    key/네트워크 부재 시 스크립트가 비영(non-zero)으로 종료 → 메시지로 사유 전달.
    임베딩 API 호출이라 대기가 있을 수 있어 클라이언트는 스피너 표시.
    """
    if not BUILD_SEM_SCRIPT.exists():
        raise HTTPException(status_code=404, detail="build-semantic-index.py not found")
    cmd = [sys.executable, str(BUILD_SEM_SCRIPT)]
    if full:
        cmd.append('--full')
    try:
        r = subprocess.run(cmd, cwd=str(CLAUDE_DIR), capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="build timed out (>900s)")
    out_lines = [ln for ln in (r.stdout or '').strip().splitlines() if ln.strip()]
    err_lines = [ln for ln in (r.stderr or '').strip().splitlines() if ln.strip()]
    ok = r.returncode == 0
    # 성공 시 마지막 stdout 요약, 실패 시 마지막 stderr 사유
    message = (out_lines[-1] if ok and out_lines else '') or (err_lines[-1] if err_lines else '') \
        or (out_lines[-1] if out_lines else '완료')
    # 최신 커버리지도 함께
    status = ''
    try:
        s = subprocess.run([sys.executable, str(BUILD_SEM_SCRIPT), '--status'],
                           cwd=str(CLAUDE_DIR), capture_output=True, text=True, timeout=30)
        status = (s.stdout or '').strip()
    except Exception:
        pass
    return {"ok": ok, "returncode": r.returncode, "message": message, "status": status}


# search-index.json 서빙 (검색 시에만 lazy load되는 검색용 텍스트)
@app.get("/search-index.json")
async def search_index_file():
    search_file = CLAUDE_DIR / 'search-index.json'
    if search_file.exists():
        return FileResponse(
            search_file,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )
    return JSONResponse({"items": {}})

# session-tags.json 서빙 (GET으로 직접 접근용)
@app.get("/session-tags.json")
async def session_tags_file():
    if TAGS_FILE.exists():
        return FileResponse(TAGS_FILE)
    return JSONResponse({})

# session-descriptions.json 서빙 (GET으로 직접 접근용)
@app.get("/session-descriptions.json")
async def session_descriptions_file():
    if DESCRIPTIONS_FILE.exists():
        return FileResponse(DESCRIPTIONS_FILE)
    return JSONResponse({})

# ghost-sessions.json 서빙
@app.get("/ghost-sessions.json")
async def ghost_sessions_file():
    ghost_file = CLAUDE_DIR / 'ghost-sessions.json'
    if ghost_file.exists():
        return FileResponse(
            ghost_file,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )
    return JSONResponse({"items": [], "totalGhostSessions": 0})

# ── Compaction chain resolution ───────────────────────────────────────────
# When a conversation runs out of context it is compacted and continued in a NEW
# session file whose head is a `compact_boundary` system message (or an
# isCompactSummary user message). The pre-compaction conversation lives in an
# EARLIER session file, linked via compact_boundary.logicalParentUuid. This
# endpoint walks that chain back to the original start so the viewer can prepend
# the earlier history.
PROJECTS_DIR = CLAUDE_DIR / 'projects'

def _find_session_file(session_id: str):
    matches = list(PROJECTS_DIR.glob(f'*/{session_id}.jsonl'))
    return matches[0] if matches else None

def _head_logical_parent(path):
    """If the file's conversation head is an EXTERNAL compaction continuation
    (no real user/assistant message before the compaction boundary), return its
    logicalParentUuid. Otherwise return None (original start or in-place compact)."""
    real_before = 0
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                t = d.get('type')
                if t == 'system' and d.get('subtype') == 'compact_boundary':
                    return d.get('logicalParentUuid') if real_before == 0 else None
                if t in ('user', 'assistant'):
                    if d.get('isCompactSummary'):
                        return d.get('parentUuid') if real_before == 0 else None
                    real_before += 1
                    if real_before > 3:
                        return None
    except Exception:
        return None
    return None

def _real_count_until(path, boundary_uuid):
    """Count real (non-meta) user/assistant messages that appear before boundary_uuid.
    Returns (count, found)."""
    cnt = 0
    found = False
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get('uuid') == boundary_uuid:
                    found = True
                    break
                if d.get('type') in ('user', 'assistant') and not d.get('isMeta') and not d.get('isCompactSummary'):
                    cnt += 1
    except Exception:
        return 0, False
    return cnt, found

_RG_BIN = shutil.which('rg') or ('/opt/homebrew/bin/rg' if Path('/opt/homebrew/bin/rg').exists() else None)

def _grep_files(uuid: str):
    """Return .jsonl files containing `uuid`. Prefers ripgrep (fast over the ~14GB
    projects dir); falls back to grep. The projects dir holds huge base64 image
    lines, so a plain recursive grep is far too slow — ripgrep is required in practice."""
    if _RG_BIN:
        try:
            out = subprocess.run(
                [_RG_BIN, '-l', '-m1', '--iglob', '*.jsonl', uuid, str(PROJECTS_DIR)],
                capture_output=True, text=True, timeout=20
            )
            return [f for f in out.stdout.strip().split('\n') if f]
        except Exception:
            pass
    try:
        out = subprocess.run(
            ['grep', '-rlF', '--include=*.jsonl', uuid, str(PROJECTS_DIR)],
            capture_output=True, text=True, timeout=25
        )
        return [f for f in out.stdout.strip().split('\n') if f]
    except Exception:
        return []

def _file_with_uuid(uuid: str, exclude: set):
    """Find project files containing this uuid; among candidates (excluding already-
    visited files) pick the one where the uuid is present with the MOST preceding
    real conversation — that is the parent session."""
    best, best_cnt = None, -1
    for f in _grep_files(uuid):
        if not f or f in exclude:
            continue
        cnt, found = _real_count_until(f, uuid)
        if found and cnt > best_cnt:
            best, best_cnt = f, cnt
    return best, max(best_cnt, 0)

@app.get("/api/history-chain/{session_id}")
async def history_chain(session_id: str):
    """Return the ordered list of ancestor segments (oldest first) for a compacted
    continuation session, plus the total pre-compaction message count."""
    cur = _find_session_file(session_id)
    if not cur:
        return {"hasAncestors": False, "segments": [], "ancestorMessageCount": 0}
    segments = []
    total = 0
    seen = {str(cur)}
    cursor = cur
    for _ in range(20):  # depth cap
        lp = _head_logical_parent(cursor)
        if not lp:
            break
        parent, cnt = _file_with_uuid(lp, seen)
        if not parent:
            break
        seen.add(parent)
        p = Path(parent)
        segments.insert(0, {
            "projectFolder": p.parent.name,
            "fileName": p.name,
            "untilUuid": lp,
            "messageCount": cnt,
        })
        total += cnt
        cursor = parent
    return {"hasAncestors": len(segments) > 0, "segments": segments, "ancestorMessageCount": total}

# projects 폴더 정적 파일 서빙
app.mount("/projects", StaticFiles(directory=str(CLAUDE_DIR / 'projects')), name="projects")

def main():
    parser = argparse.ArgumentParser(description='Claude History Viewer Server')
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind (default: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=8080, help='Port to bind (default: 8080)')
    parser.add_argument('--skip-index', action='store_true', help='Skip running update-index.py on startup')
    args = parser.parse_args()

    print(f"\n🚀 Claude History Viewer Server")
    print(f"   http://{args.host}:{args.port}/history-viewer.html")
    print(f"\n📁 Serving from: {CLAUDE_DIR}")

    # 시작 시 update-index.py 실행
    if not args.skip_index:
        print("📊 Updating session index...")
        if run_update_index():
            print("   Index updated successfully")
        else:
            print("   Warning: Failed to update index")

    print(f"\n🏷️  Tags API: /api/tags")
    print(f"✏️  Rename API: /api/rename")
    print(f"📝 Description API: /api/description")
    print(f"🗑️  Delete API: /api/delete")
    print(f"▶️  Resume API: /api/resume")
    print(f"🔄 Update Index API: /api/update-index")
    print(f"\nPress Ctrl+C to stop\n")

    uvicorn.run(app, host=args.host, port=args.port)

if __name__ == '__main__':
    main()
