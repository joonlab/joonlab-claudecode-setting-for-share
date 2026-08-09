#!/usr/bin/env python3
"""홈 공유 설정파일의 세션 간 lost update 탐지.

문제
----
세션의 98%가 ~/ 에서 실행되고 10개 넘게 동시에 도는 환경에서는, 아래 파일들을 모든 세션이
동시에 고칠 수 있다:

    ~/.claude/settings.json · settings.local.json · CLAUDE.md · ~/.config/cmux/cmux.json

A 가 읽고 → B 가 쓰고 → A 가 자기 버전으로 덮으면 B 의 변경이 **에러 없이** 사라진다.
Edit 도구의 "읽은 뒤 바뀌었나" 검사는 세션 안에서만 유효해서 다른 세션의 쓰기를 못 본다.

동작
----
    PostToolUse(Read|Edit|Write)  → 그 시점 파일 해시를 세션별로 기록
    PreToolUse(Edit|Write)        → 기록과 현재 해시를 비교. 다르면 **차단**(exit 2)

차단은 손실이 아니라 지연이다 — 에이전트가 다시 읽고 변경을 얹으면 된다. 반대로 통과시키면
조용히 사라지고 복구 근거도 남지 않는다.

오탐 방지
--------
- 기록이 없으면 통과시킨다. 신규 Write 는 선행 Read 가 없는 게 정상이다.
- 자기 자신의 쓰기 직후에는 PostToolUse 가 해시를 갱신하므로 연속 편집이 막히지 않는다.
- 훅 자체의 예외는 절대 작업을 막지 않는다(전부 통과 처리).

로그: ~/.claude/logs/shared-config-guard.log
끄기: SHARED_CONFIG_GUARD_DISABLE=1
"""
import hashlib
import json
import os
import sys
import datetime as dt

HOME = os.path.expanduser("~")
STATE_DIR = os.path.join(HOME, ".claude", ".shared-guard")
LOG = os.path.join(HOME, ".claude", "logs", "shared-config-guard.log")

WATCHED = {
    os.path.join(HOME, ".claude", "settings.json"),
    os.path.join(HOME, ".claude", "settings.local.json"),
    os.path.join(HOME, ".claude", "CLAUDE.md"),
    os.path.join(HOME, ".config", "cmux", "cmux.json"),
}


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {msg}\n")
    except Exception:
        pass


def sha(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:16]
    except OSError:
        return None


def slot(session_id, path):
    key = hashlib.sha256(path.encode()).hexdigest()[:12]
    return os.path.join(STATE_DIR, session_id or "nosession", key)


def main():
    if os.environ.get("SHARED_CONFIG_GUARD_DISABLE"):
        return 0
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    tool = payload.get("tool_name") or ""
    if tool not in ("Read", "Edit", "Write", "NotebookEdit"):
        return 0

    path = (payload.get("tool_input") or {}).get("file_path") or ""
    if not path:
        return 0
    path = os.path.realpath(os.path.expanduser(path))
    if path not in WATCHED:
        return 0

    session = payload.get("session_id") or "nosession"
    event = payload.get("hook_event_name") or ""
    p = slot(session, path)
    cur = sha(path)

    # --- 쓰기/읽기 이후: 현재 상태를 이 세션의 기준선으로 기록 ---
    if event == "PostToolUse":
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as fh:
                fh.write(cur or "")
        except Exception:
            pass
        return 0

    # --- 쓰기 직전: 기준선과 대조 ---
    if event != "PreToolUse" or tool == "Read":
        return 0

    try:
        with open(p) as fh:
            base = fh.read().strip()
    except OSError:
        log(f"pass(기준선 없음) {tool} {os.path.basename(path)} session={session[:8]}")
        return 0

    if not base or not cur or base == cur:
        return 0

    log(f"BLOCK {tool} {os.path.basename(path)} session={session[:8]} base={base} now={cur}")
    print(
        f"[shared-config-guard] {path} 가 이 세션이 마지막으로 본 뒤 **다른 곳에서 변경**됐습니다.\n"
        f"  이 세션 기준: {base}  /  현재 파일: {cur}\n"
        f"이대로 쓰면 그 변경이 조용히 사라집니다(다른 세션의 lost update).\n"
        f"→ 파일을 다시 Read 해서 현재 내용을 확인하고, 그 위에 변경을 다시 얹으세요.\n"
        f"→ 무엇이 바뀌었는지는 `cd ~/.claude && git diff -- {path}` 로 볼 수 있습니다.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:      # 훅 버그가 작업을 막아선 안 된다
        log(f"훅 예외(통과 처리): {exc}")
        sys.exit(0)
