#!/usr/bin/env python3
"""세션 .jsonl 에서 조사에 필요한 축만 뽑는다.

왜 필요한가: 오래 굴린 프로젝트의 세션은 합쳐서 수백 MB가 된다(실측 189MB). 통독은 불가능하고,
에이전트마다 제각기 파싱하면 결과가 어긋난다. 축을 고정해 같은 방식으로 뽑는다.

★사용자 프롬프트에는 CLAUDE.md·MEMORY.md·system-reminder 가 통째로 주입돼 있다.
  그대로 읽으면 다른 프로젝트 이름이 전부 섞여 들어와 조사가 오염된다. 반드시 걷어낸다.
"""
import argparse
import json
import re
from collections import Counter, OrderedDict

# 주입 블록 — 프롬프트 앞뒤에 붙는 것들
INJECT_PATTERNS = [
    re.compile(r"<system-reminder>.*?</system-reminder>", re.S),
    re.compile(r"<command-name>.*?</command-message>", re.S),
    re.compile(r"<local-command-stdout>.*?</local-command-stdout>", re.S),
    re.compile(r"Codebase and user instructions are shown below.*", re.S),
    re.compile(r"# claudeMd.*", re.S),
    re.compile(r"\[스킬 라우터\][^\n]*\n?"),
    re.compile(r"^Contents of (/Users|/home)/[^/]+/\.claude/CLAUDE\.md.*", re.S | re.M),
]


def clean(text):
    if not isinstance(text, str):
        return ""
    for p in INJECT_PATTERNS:
        text = p.sub("", text)
    return text.strip()


def content_text(content):
    """content 가 str 이거나 블록 리스트인 두 형태를 모두 처리."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text":
                out.append(b.get("text", ""))
        return "\n".join(out)
    return ""


def iter_records(path):
    with open(path, errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                continue


def tool_uses(rec):
    msg = rec.get("message")
    if not isinstance(msg, dict):
        return
    content = msg.get("content")
    if not isinstance(content, list):
        return
    for b in content:
        if isinstance(b, dict) and b.get("type") == "tool_use":
            yield b.get("name", ""), b.get("input", {}) or {}


def mode_user(path, limit):
    """사용자 지시만. 주입 제거 후 비면 버린다."""
    n = 0
    for rec in iter_records(path):
        if rec.get("type") != "user":
            continue
        msg = rec.get("message")
        if not isinstance(msg, dict):
            continue
        # tool_result 만 든 user 레코드는 사용자 발화가 아니다
        c = msg.get("content")
        if isinstance(c, list) and all(
            isinstance(b, dict) and b.get("type") == "tool_result" for b in c
        ):
            continue
        txt = clean(content_text(c))
        if not txt or len(txt) < 4:
            continue
        ts = (rec.get("timestamp") or "")[:16]
        n += 1
        print(f"\n[{n}] {ts}\n{txt[:1800]}")
        if limit and n >= limit:
            break


def mode_artifacts(path, limit):
    """Write/Edit 로 만든·고친 파일 경로 집계 = 산출물의 1차 근거."""
    written, edited = Counter(), Counter()
    for rec in iter_records(path):
        for name, inp in tool_uses(rec):
            fp = inp.get("file_path") or inp.get("notebook_path")
            if not fp:
                continue
            if name == "Write":
                written[fp] += 1
            elif name in ("Edit", "NotebookEdit", "MultiEdit"):
                edited[fp] += 1
    print("=== WRITE (신규 생성) ===")
    for fp, c in written.most_common(limit or 200):
        print(f"{c:>3}x {fp}")
    print("\n=== EDIT (수정) ===")
    for fp, c in edited.most_common(limit or 200):
        print(f"{c:>3}x {fp}")


def mode_commands(path, limit):
    """git/배포/생성 계열 Bash 만. 전체 Bash 는 너무 많다."""
    pat = re.compile(
        r"git (commit|push|init|tag)|vercel|wrangler|npm run (build|deploy)|"
        r"gh (repo|release)|python3? .*(gen_|build_|render_|run_gate|export_|ingest_|qa_|pack_)|"
        r"ffmpeg|rclone|pm2 ",
        re.I,
    )
    seen = OrderedDict()
    for rec in iter_records(path):
        for name, inp in tool_uses(rec):
            if name != "Bash":
                continue
            cmd = (inp.get("command") or "").strip()
            if not cmd or not pat.search(cmd):
                continue
            key = cmd[:400]
            if key not in seen:
                seen[key] = (rec.get("timestamp") or "")[:16]
    for i, (cmd, ts) in enumerate(seen.items()):
        if limit and i >= limit:
            break
        print(f"[{ts}] {cmd}")


def mode_tail(path, limit):
    """마지막 대화 — 세션이 어디서 어떻게 끝났는지."""
    recs = [r for r in iter_records(path) if r.get("type") in ("user", "assistant")]
    for rec in recs[-(limit or 20):]:
        msg = rec.get("message") or {}
        c = msg.get("content")
        if isinstance(c, list) and all(
            isinstance(b, dict) and b.get("type") == "tool_result" for b in c
        ):
            continue
        txt = clean(content_text(c))
        if not txt:
            continue
        ts = (rec.get("timestamp") or "")[:16]
        print(f"\n--- {rec.get('type')} {ts} ---\n{txt[:1500]}")


def mode_stats(path, _limit):  # 시그니처 통일용으로 limit 을 받되 쓰지 않는다
    tools = Counter()
    types = Counter()
    first = last = None
    for rec in iter_records(path):
        types[rec.get("type", "?")] += 1
        ts = rec.get("timestamp")
        if ts:
            first = first or ts
            last = ts
        for name, _ in tool_uses(rec):
            tools[name] += 1
    print("기간:", (first or "?")[:19], "~", (last or "?")[:19])
    print("레코드:", dict(types))
    print("도구:", dict(tools.most_common(20)))


MODES = {
    "user": mode_user,
    "artifacts": mode_artifacts,
    "commands": mode_commands,
    "tail": mode_tail,
    "stats": mode_stats,
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--mode", default="stats", choices=sorted(MODES))
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    MODES[a.mode](a.path, a.limit)
