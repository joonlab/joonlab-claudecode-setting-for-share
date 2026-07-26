#!/usr/bin/env python3
"""Claude History Viewer — 시맨틱 검색 인덱스 빌드 (2026-07-23)

큐레이션(이름 있는) 세션만 gemini-embedding-001(768d)로 임베딩해 semantic-index.db에 저장한다.
정화된 대화 텍스트(conv = 사용자 입력 + Claude 답변)는 search-index.db의 fts 테이블에서 그대로
재사용하므로, 도구 입출력은 애초에 유입되지 않는다(요청 #2 원칙 보존).

렉시컬(FTS5) 인덱스는 update-index.py가 전체 세션에 대해 계속 유지한다. 이 스크립트는 그 위에
시맨틱 레이어만 얹으며, update-index의 60초 주기에는 포함되지 않는다(비용/지연 회피 — 수동/가끔 실행).

임베딩 로직(embed/pack/unpack/api_key)은 ~/.claude/scripts/note-search.py의 검증된 패턴을 이식했다.

사용법:
  build-semantic-index.py                # 증분 빌드 (이름 있는 세션 대상, 변경분만)
  build-semantic-index.py --full         # 전체 재구축
  build-semantic-index.py --status       # 커버리지·최종 빌드 시각
"""
import argparse, hashlib, json, math, os, sqlite3, struct, subprocess, sys, time, unicodedata
import urllib.request

CLAUDE = os.path.expanduser('~/.claude')
SEARCH_DB = os.path.join(CLAUDE, 'search-index.db')   # 렉시컬(conv/deep) 원천
SEM_DB = os.path.join(CLAUDE, 'semantic-index.db')    # 이 스크립트가 생성
NAMES_FILE = os.path.join(CLAUDE, 'session-names.json')
EMBED_MODEL = 'gemini-embedding-001'
DIM = 768
BATCH = 64
CHUNK_MAX = 1800        # chars per chunk
MAX_CHUNKS = 60         # 세션당 청크 상한 (대형세션 캡)


def api_key():
    k = os.environ.get('GEMINI_PAID_API_KEY')
    if k:
        return k
    try:
        return subprocess.check_output(
            ['security', 'find-generic-password', '-s', 'GEMINI_PAID_API_KEY', '-w'],
            stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def embed(texts, task, key):
    reqs = [{'model': f'models/{EMBED_MODEL}',
             'content': {'parts': [{'text': t[:8000]}]},
             'taskType': task, 'outputDimensionality': DIM} for t in texts]
    body = json.dumps({'requests': reqs}).encode()
    url = (f'https://generativelanguage.googleapis.com/v1beta/models/'
           f'{EMBED_MODEL}:batchEmbedContents?key={key}')
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    vecs = []
    for e in data['embeddings']:
        v = e['values']
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        vecs.append([x / n for x in v])
    return vecs


def pack(v):
    return struct.pack(f'{len(v)}f', *v)


def unpack(b):
    return struct.unpack(f'{len(b) // 4}f', b)


def db():
    c = sqlite3.connect(SEM_DB)
    c.executescript('''
      CREATE TABLE IF NOT EXISTS sem_files(key TEXT PRIMARY KEY, mtime REAL, sha TEXT, nchunks INTEGER);
      CREATE TABLE IF NOT EXISTS sem_chunks(id INTEGER PRIMARY KEY, key TEXT, ord INTEGER, text TEXT);
      CREATE TABLE IF NOT EXISTS sem_embeddings(chunk_id INTEGER PRIMARY KEY, vec BLOB);
      CREATE INDEX IF NOT EXISTS idx_sem_chunks_key ON sem_chunks(key);
      CREATE TABLE IF NOT EXISTS sem_meta(k TEXT PRIMARY KEY, v TEXT);
    ''')
    return c


def curated_keys():
    """이름 있는 세션 = 큐레이션 집합. names의 키(sessionId)를 반환."""
    try:
        names = json.load(open(NAMES_FILE))
    except Exception:
        names = {}
    return [k for k, v in names.items() if v]


def conv_and_mtime(sconn, key):
    row = sconn.execute('SELECT conv FROM fts WHERE key=? LIMIT 1', (key,)).fetchone()
    conv = row[0] if row else ''
    m = sconn.execute('SELECT mtime FROM meta WHERE key=? LIMIT 1', (key,)).fetchone()
    mtime = m[0] if m else 0.0
    return conv, mtime


def chunk(conv):
    conv = unicodedata.normalize('NFC', conv or '').strip()
    out = []
    while conv and len(out) < MAX_CHUNKS:
        out.append(conv[:CHUNK_MAX])
        conv = conv[CHUNK_MAX:]
    return out


def sha16(text):
    return hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest()[:16]


def build(full=False, quiet=False):
    if not os.path.exists(SEARCH_DB):
        print('search-index.db 없음 — 먼저 update-index.py 실행 필요', file=sys.stderr)
        return 1
    key = api_key()
    if not key:
        print('GEMINI_PAID_API_KEY 없음 — 시맨틱 빌드 불가(렉시컬 검색은 계속 동작)', file=sys.stderr)
        return 2

    c = db()
    if full:
        for t in ['sem_files', 'sem_chunks', 'sem_embeddings']:
            c.execute(f'DELETE FROM {t}')
        c.commit()

    sconn = sqlite3.connect(f'file:{SEARCH_DB}?mode=ro', uri=True)
    keys = curated_keys()
    known = {k: (m, s) for k, m, s in c.execute('SELECT key, mtime, sha FROM sem_files')}

    # 큐레이션에서 빠진(이름 제거된) 세션은 시맨틱 인덱스에서도 제거
    cur_set = set(keys)
    for stale_key in [k for k in known if k not in cur_set]:
        for (cid,) in c.execute('SELECT id FROM sem_chunks WHERE key=?', (stale_key,)):
            c.execute('DELETE FROM sem_embeddings WHERE chunk_id=?', (cid,))
        c.execute('DELETE FROM sem_chunks WHERE key=?', (stale_key,))
        c.execute('DELETE FROM sem_files WHERE key=?', (stale_key,))

    pending = []   # (key, mtime, sha, [chunks])
    for k in keys:
        conv, mtime = conv_and_mtime(sconn, k)
        if not conv.strip():
            continue
        s = sha16(conv)
        if k in known and known[k][1] == s:
            continue   # 변경 없음 → skip
        chunks = chunk(conv)
        if not chunks:
            continue
        pending.append((k, mtime, s, chunks))

    if not pending:
        c.execute("INSERT OR REPLACE INTO sem_meta VALUES('last_build', ?)",
                  (time.strftime('%Y-%m-%d %H:%M:%S'),))
        c.commit()
        if not quiet:
            print(f'시맨틱 인덱스 최신 상태 · {coverage_str(c, keys)}')
        return 0

    # 재빌드 대상 세션의 기존 청크 제거
    for k, _, _, _ in pending:
        for (cid,) in c.execute('SELECT id FROM sem_chunks WHERE key=?', (k,)):
            c.execute('DELETE FROM sem_embeddings WHERE chunk_id=?', (cid,))
        c.execute('DELETE FROM sem_chunks WHERE key=?', (k,))
        c.execute('DELETE FROM sem_files WHERE key=?', (k,))

    # 청크 삽입 + 배치 임베딩
    to_embed = []   # (chunk_id, text)
    for k, mtime, s, chunks in pending:
        for i, ch in enumerate(chunks):
            cur = c.execute('INSERT INTO sem_chunks(key, ord, text) VALUES(?,?,?)', (k, i, ch))
            to_embed.append((cur.lastrowid, ch))
        c.execute('INSERT OR REPLACE INTO sem_files VALUES(?,?,?,?)', (k, mtime, s, len(chunks)))

    embedded = 0
    for i in range(0, len(to_embed), BATCH):
        batch = to_embed[i:i + BATCH]
        vecs = embed([t for _, t in batch], 'RETRIEVAL_DOCUMENT', key)
        for (cid, _), v in zip(batch, vecs):
            c.execute('INSERT OR REPLACE INTO sem_embeddings VALUES(?,?)', (cid, pack(v)))
        embedded += len(batch)
        if not quiet:
            print(f'  임베딩 {embedded}/{len(to_embed)} 청크...', file=sys.stderr)

    c.execute("INSERT OR REPLACE INTO sem_meta VALUES('last_build', ?)",
              (time.strftime('%Y-%m-%d %H:%M:%S'),))
    c.commit()
    if not quiet:
        print(f'시맨틱 빌드 완료: 세션 {len(pending)}개 갱신, 청크 {len(to_embed)} · {coverage_str(c, keys)}')
    return 0


def count_embeddable(keys):
    """이름 세션 중 search-index.db에 대화(conv)가 실제로 존재하는(=임베딩 가능한) 세션 수.
    나머지는 세션 .jsonl이 삭제/유실돼 임베딩할 내용 자체가 없는 '고아 이름'."""
    if not os.path.exists(SEARCH_DB):
        return 0
    sconn = sqlite3.connect(f'file:{SEARCH_DB}?mode=ro', uri=True)
    try:
        return sum(1 for k in keys
                   if sconn.execute('SELECT 1 FROM fts WHERE key=? LIMIT 1', (k,)).fetchone())
    finally:
        sconn.close()


def coverage_str(c, keys):
    """'임베딩 45/45세션 · 이름 108개 중 63개는 대화 없음(유실)' 형태의 커버리지 문구."""
    nf = c.execute('SELECT COUNT(*) FROM sem_files').fetchone()[0]
    emb = count_embeddable(keys)
    orphan = len(keys) - emb
    s = f'임베딩 {nf}/{emb}세션'
    if orphan:
        s += f' · 이름 {len(keys)}개 중 {orphan}개는 대화 없음(세션 삭제/유실)'
    return s


def status():
    if not os.path.exists(SEM_DB):
        print('semantic-index.db 없음 — build 먼저 실행'); return
    c = db()
    nc = c.execute('SELECT COUNT(*) FROM sem_chunks').fetchone()[0]
    last = (c.execute("SELECT v FROM sem_meta WHERE k='last_build'").fetchone() or ['없음'])[0]
    print(f'{coverage_str(c, curated_keys())} · 청크 {nc} · 최종 빌드 {last}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--full', action='store_true', help='전체 재구축')
    ap.add_argument('--status', action='store_true', help='커버리지 조회')
    a = ap.parse_args()
    if a.status:
        status()
    else:
        sys.exit(build(full=a.full))
