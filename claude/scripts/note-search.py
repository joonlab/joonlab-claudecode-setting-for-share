#!/usr/bin/env python3
# 노트 하이브리드 검색 — SQLite FTS5 렉시컬 + 임베딩 시맨틱. 검색 시 변경분 자동 증분 재색인.
# 폴더 지정:  NOTES_DIR=~/my-notes python3 note-search.py search "질의"
"""노트 하이브리드 검색 (개선, 2026-07-19)

렉시컬(SQLite FTS5 trigram·BM25) + 시맨틱(gemini-embedding-001·768d) 검색을 RRF로 융합해
노트 폴더 전체를 에이전트가 CLI로 조회한다. 검색 시 스테일 파일을 자동 증분 재색인한다(자동 갱신).
임베딩 키/네트워크 부재 시 렉시컬 전용으로 자동 강등.

사용법:
  note-search.py index [--full]          # 색인 (증분 / --full 전체 재구축)
  note-search.py search "질의" [--k 8] [--folder 13_Troubleshooting] [--lexical-only] [--json]
  note-search.py status                  # 커버리지·최종 색인 시각
"""
import argparse, hashlib, json, math, os, re, sqlite3, struct, subprocess, sys, time, unicodedata
import urllib.request

# 내 노트 폴더. NOTES_DIR 환경변수로 덮어쓸 수 있습니다.
NOTES = os.path.expanduser(os.environ.get('NOTES_DIR', '~/notes'))
DB_DIR = os.path.join(NOTES, '.search')
DB = os.path.join(DB_DIR, 'index.db')
EMBED_MODEL = 'gemini-embedding-001'
DIM = 768
BATCH = 64
CHUNK_MAX = 1800  # chars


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


def db():
    os.makedirs(DB_DIR, exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript('''
      CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, mtime REAL, sha TEXT, title TEXT);
      CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, path TEXT, heading TEXT, text TEXT);
      CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, content=chunks, content_rowid=id, tokenize='trigram');
      CREATE TABLE IF NOT EXISTS embeddings(chunk_id INTEGER PRIMARY KEY, vec BLOB);
      CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
    ''')
    return c


def list_docs():
    out = []
    for root, dirs, files in os.walk(NOTES):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '.search']
        for f in files:
            if f.endswith('.md') or f == 'llms.txt':
                out.append(os.path.join(root, f))
    return sorted(out)


def chunk_file(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    rel = os.path.relpath(path, NOTES)
    title = rel
    m = re.search(r'^#\s+(.+)$', text, re.M)
    if m:
        title = m.group(1).strip()
    parts = re.split(r'(?m)^(##\s+.+)$', text)
    chunks = []  # (heading, body)
    if len(parts) == 1:
        chunks.append(('', text))
    else:
        if parts[0].strip():
            chunks.append(('', parts[0]))
        for i in range(1, len(parts), 2):
            heading = parts[i].lstrip('#').strip()
            body = parts[i + 1] if i + 1 < len(parts) else ''
            chunks.append((heading, parts[i] + '\n' + body))
    final = []
    for heading, body in chunks:
        body = body.strip()
        if not body:
            continue
        prefix = f'[{rel}] {title}' + (f' — {heading}' if heading else '') + '\n'
        while body:
            final.append((heading, unicodedata.normalize('NFC', prefix + body[:CHUNK_MAX])))
            body = body[CHUNK_MAX:]
    return title, final


def embed(texts, task, key):
    reqs = [{'model': f'models/{EMBED_MODEL}',
             'content': {'parts': [{'text': t[:8000]}]},
             'taskType': task, 'outputDimensionality': DIM} for t in texts]
    body = json.dumps({'requests': reqs}).encode()
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{EMBED_MODEL}:batchEmbedContents?key={key}'
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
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
    return struct.unpack(f'{len(b)//4}f', b)


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()[:16]


def index(full=False, quiet=False):
    c = db()
    key = api_key()
    if full:
        for t in ['files', 'chunks', 'embeddings']:
            c.execute(f'DELETE FROM {t}')
        c.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')")
    known = {p: (m, s) for p, m, s in c.execute('SELECT path, mtime, sha FROM files')}
    docs = list_docs()
    doc_set = set(docs)
    # 삭제된 파일 정리
    for p in list(known):
        if p not in doc_set:
            for (cid,) in c.execute('SELECT id FROM chunks WHERE path=?', (p,)):
                c.execute("INSERT INTO chunks_fts(chunks_fts, rowid, text) VALUES('delete', ?, (SELECT text FROM chunks WHERE id=?))", (cid, cid))
                c.execute('DELETE FROM embeddings WHERE chunk_id=?', (cid,))
            c.execute('DELETE FROM chunks WHERE path=?', (p,))
            c.execute('DELETE FROM files WHERE path=?', (p,))
    stale = [p for p in docs if p not in known or abs(known[p][0] - os.path.getmtime(p)) > 1e-6 and known[p][1] != sha(p)
             or (p in known and known[p][1] != sha(p))]
    stale = [p for p in docs if p not in known or known[p][1] != sha(p)]
    new_chunks = []
    for p in stale:
        for (cid,) in c.execute('SELECT id FROM chunks WHERE path=?', (p,)):
            c.execute("INSERT INTO chunks_fts(chunks_fts, rowid, text) VALUES('delete', ?, (SELECT text FROM chunks WHERE id=?))", (cid, cid))
            c.execute('DELETE FROM embeddings WHERE chunk_id=?', (cid,))
        c.execute('DELETE FROM chunks WHERE path=?', (p,))
        title, chunks = chunk_file(p)
        for heading, text in chunks:
            cur = c.execute('INSERT INTO chunks(path, heading, text) VALUES(?,?,?)', (p, heading, text))
            c.execute('INSERT INTO chunks_fts(rowid, text) VALUES(?,?)', (cur.lastrowid, text))
            new_chunks.append((cur.lastrowid, text))
        c.execute('INSERT OR REPLACE INTO files VALUES(?,?,?,?)', (p, os.path.getmtime(p), sha(p), title))
    embedded = 0
    if new_chunks and key:
        try:
            for i in range(0, len(new_chunks), BATCH):
                batch = new_chunks[i:i + BATCH]
                vecs = embed([t for _, t in batch], 'RETRIEVAL_DOCUMENT', key)
                for (cid, _), v in zip(batch, vecs):
                    c.execute('INSERT OR REPLACE INTO embeddings VALUES(?,?)', (cid, pack(v)))
                embedded += len(batch)
        except Exception as e:
            if not quiet:
                print(f'(임베딩 실패 — 렉시컬만 갱신: {e})', file=sys.stderr)
    c.execute("INSERT OR REPLACE INTO meta VALUES('last_index', ?)", (time.strftime('%Y-%m-%d %H:%M:%S'),))
    c.commit()
    if not quiet:
        print(f'색인: 문서 {len(docs)}개 (갱신 {len(stale)}, 청크 {len(new_chunks)}, 임베딩 {embedded})')
    return c


def search(query, k=8, folder=None, lexical_only=False, as_json=False):
    c = index(quiet=True)  # 검색 전 자동 증분 갱신 (스테일 자가 치유)
    query = unicodedata.normalize('NFC', query)
    ranks = {}  # chunk_id -> [lex_rank, sem_rank]

    # 렉시컬 (FTS5 trigram BM25)
    try:
        q = '"' + query.replace('"', '""') + '"'
        rows = c.execute('SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT 30', (q,)).fetchall()
    except sqlite3.OperationalError:
        rows = []
    if not rows:  # trigram 미스(짧은 질의·불일치) → 토큰 OR 재시도
        toks = [t for t in re.split(r'\s+', query) if len(t) >= 2]
        if toks:
            q = ' OR '.join('"' + t.replace('"', '""') + '"' for t in toks)
            try:
                rows = c.execute('SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT 30', (q,)).fetchall()
            except sqlite3.OperationalError:
                rows = []
    for r_i, (cid,) in enumerate(rows):
        ranks.setdefault(cid, [None, None])[0] = r_i

    # 시맨틱
    key = None if lexical_only else api_key()
    if key:
        try:
            qv = embed([query], 'RETRIEVAL_QUERY', key)[0]
            scored = []
            for cid, blob in c.execute('SELECT chunk_id, vec FROM embeddings'):
                v = unpack(blob)
                scored.append((sum(a * b for a, b in zip(qv, v)), cid))
            scored.sort(reverse=True)
            for r_i, (_, cid) in enumerate(scored[:30]):
                ranks.setdefault(cid, [None, None])[1] = r_i
        except Exception as e:
            print(f'(시맨틱 강등 — 렉시컬 전용: {e})', file=sys.stderr)

    # RRF 융합 → 파일 단위 집계
    fused = []
    for cid, (lr, sr) in ranks.items():
        s = sum(1.0 / (60 + r) for r in (lr, sr) if r is not None)
        fused.append((s, cid, lr, sr))
    fused.sort(reverse=True)
    results, seen = [], {}
    for s, cid, lr, sr in fused:
        path, heading, text = c.execute('SELECT path, heading, text FROM chunks WHERE id=?', (cid,)).fetchone()
        if folder and f'/{folder}/' not in path + '/':
            continue
        if path in seen:
            continue
        seen[path] = True
        body = re.sub(r'\s+', ' ', text.split('\n', 1)[-1]).strip()
        results.append({'rank': len(results) + 1, 'score': round(s, 4), 'path': path,
                        'heading': heading, 'via': ('L' if lr is not None else '') + ('S' if sr is not None else ''),
                        'snippet': body[:180]})
        if len(results) >= k:
            break
    if not results:  # 실패 쿼리 수집 (C3 4점 씨앗 — 리콜 점검의 원천 데이터)
        try:
            with open(os.path.expanduser('~/.claude/logs/note-search-misses.log'), 'a', encoding='utf-8') as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{query}\n")
        except OSError:
            pass
    if as_json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    else:
        if not results:
            print('결과 없음')
        for r in results:
            print(f"{r['rank']}. [{r['via']}] {r['path']}" + (f" § {r['heading']}" if r['heading'] else ''))
            print(f"   {r['snippet']}")
    return results


def status():
    c = db()
    docs = len(list_docs())
    idx = c.execute('SELECT COUNT(*) FROM files').fetchone()[0]
    ch = c.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]
    em = c.execute('SELECT COUNT(*) FROM embeddings').fetchone()[0]
    last = (c.execute("SELECT v FROM meta WHERE k='last_index'").fetchone() or ['없음'])[0]
    cov = 100 * idx / docs if docs else 0
    ecov = 100 * em / ch if ch else 0
    print(f'문서 {docs}개 중 색인 {idx}개 ({cov:.0f}%) · 청크 {ch} · 임베딩 {em} ({ecov:.0f}%) · 최종 색인 {last}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    pi = sub.add_parser('index'); pi.add_argument('--full', action='store_true')
    ps = sub.add_parser('search'); ps.add_argument('query'); ps.add_argument('--k', type=int, default=8)
    ps.add_argument('--folder'); ps.add_argument('--lexical-only', action='store_true'); ps.add_argument('--json', action='store_true')
    sub.add_parser('status')
    a = ap.parse_args()
    if a.cmd == 'index':
        index(full=a.full)
    elif a.cmd == 'search':
        search(a.query, a.k, a.folder, a.lexical_only, a.json)
    else:
        status()
