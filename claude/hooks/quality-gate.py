#!/usr/bin/env python3
"""편집 시점 코드 품질 게이트 — Python · Shell · TypeScript.

문제
----
Claude 가 코드를 고칠 때 구문이 깨진 채로 다음 단계로 넘어가면, 그 파일을 실제로 실행하는
시점(대개 한참 뒤, 최악의 경우 launchd 무인 잡)까지 아무도 모른다. 셸 스크립트는 특히
조용히 실패한다 — `[ -n "$S" ]` 가드 하나가 빠져서 자기 세션을 닫은 2026-07-24 사고가 그랬다.

동작
----
    PostToolUse(Edit|Write) → 편집된 파일 1개를 확장자로 분기해 검사
        .py         ruff --select E9 (구문오류만)
        .sh/.bash   shellcheck --severity=error
        .ts/.tsx/…  biome (biome.json 이 있는 프로젝트에서만)

    통과 → 아무 출력 없이 exit 0
    실패 → stderr 에 짧게 적고 exit 2  ⇒ Claude 가 그 내용을 읽고 스스로 고친다
                                          (PostToolUse 의 exit 2 는 편집을 되돌리지 않는다.
                                           이미 쓰인 뒤이고, 피드백만 전달된다.)

왜 E9(구문오류)만인가
--------------------
멀티스텝 편집에서는 "지금은 틀렸지만 곧 맞아질" 중간 상태가 정상이다. edit 1 에서 import 를
추가하고 edit 2 에서 쓰는 흐름을 F401(unused import)로 지적하면 Claude 가 방금 추가한 걸
지우는 진동이 난다. 실측(2026-07-29): `def f(a): return helper(a)` (helper 미정의) 에 대해
E9 는 오탐 0, F821 은 오탐 발생. 구문오류는 **정당한 중간 상태가 존재하지 않는** 유일한 범주다.
기존 ~/.claude 의 .py 전체에 대해서도 E9 는 All checks passed 였다(기본 룰셋은 84건 경고).

자동 포맷을 기본으로 켜지 않는 이유
---------------------------------
실측: ruff format 을 기존 파일에 적용하면 claude-session-reaper.py 95줄 · pkm-lint.py 86줄이
바뀐다. 손대지도 않은 코드에 대량 diff 가 생기고, 파일이 재작성되면 Claude 의 파일 뷰가 낡아
다음 Edit 의 old_string 매칭이 깨진다. 그래서 포맷·자동수정은 **프로젝트가 명시적으로 옵트인한
곳에서만** 한다(ruff.toml / pyproject.toml[tool.ruff] / biome.json). 전역으로 켜려면
QUALITY_GATE_FORMAT=always.

Stop 게이트 연동
---------------
검사한 파일 경로를 세션별 목록에 적어둔다. session-quality-gate.py 가 턴 종료 시 그 목록만
전수 검사한다(프로젝트 전체가 아니라 '이번 턴에 건드린 것'만).

서브에이전트에서는 돌지 않는다
----------------------------
hook 은 서브에이전트 안에서도 동일하게 발화한다. Agent Teams 8명 × 편집 N회면 프로세스가
곱해지는데, 그게 2026-06-19 커널패닉·2026-07-26 CPU 스핀의 메커니즘이다. 서브에이전트 산출물은
메인에서 다시 만져지거나 Stop 게이트에서 걸린다.

로그: ~/.claude/logs/quality-gate.log
끄기: QUALITY_GATE_DISABLE=1        포맷 강제: QUALITY_GATE_FORMAT=always
"""

import datetime as dt
import json
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
LOG = os.path.join(HOME, ".claude", "logs", "quality-gate.log")
STATE_DIR = os.path.join(HOME, ".claude", ".quality-gate")

# 검사하지 않는 경로. 남의 코드·생성물·지식베이스에서는 아무 소리도 내지 않는다.
SKIP_PARTS = (
    "/node_modules/", "/.venv/", "/venv/", "/site-packages/", "/.git/",
    "/dist/", "/build/", "/.next/", "/__pycache__/", "/.Trash/",
    "/notes/", "/scratchpad/", "/.cargo/", "/.pyenv/", "/homebrew/",
)

TOOLS = {
    "ruff": (os.path.join(HOME, ".local/bin/ruff"), "/opt/homebrew/bin/ruff"),
    "shellcheck": ("/opt/homebrew/bin/shellcheck", "/usr/local/bin/shellcheck"),
    "biome": ("/opt/homebrew/bin/biome", os.path.join(HOME, ".local/bin/biome")),
}


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {msg}\n")
    except Exception:
        pass


def tool(name):
    """설치된 실행파일 경로. 없으면 None → 그 언어는 조용히 건너뛴다."""
    for p in TOOLS.get(name, ()):
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def run(argv, timeout=8):
    """(exit_code, 합쳐진 출력). 실행 자체가 실패하면 (0, '') = 통과 취급."""
    try:
        r = subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout,
            cwd=os.path.dirname(argv[-1]) if os.path.isfile(argv[-1]) else None,
        )
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as exc:
        log(f"도구 실행 실패({argv[0]}): {exc}")
        return 0, ""


def project_root(path):
    """.git 을 기준으로 프로젝트 루트를 찾는다. HOME 위로는 절대 올라가지 않는다."""
    d = os.path.dirname(path)
    while d.startswith(HOME) and d != HOME:
        if os.path.isdir(os.path.join(d, ".git")):
            return d
        d = os.path.dirname(d)
    return None


def opted_in(path, names, pyproject_key=None):
    """프로젝트가 이 포매터를 쓰겠다고 명시했는가(설정 파일 존재)."""
    d = os.path.dirname(path)
    while d.startswith(HOME) and d != HOME:
        for n in names:
            if os.path.isfile(os.path.join(d, n)):
                return True
        if pyproject_key:
            pp = os.path.join(d, "pyproject.toml")
            if os.path.isfile(pp):
                try:
                    with open(pp, encoding="utf-8", errors="ignore") as fh:
                        if pyproject_key in fh.read():
                            return True
                except OSError:
                    pass
        if os.path.isdir(os.path.join(d, ".git")):
            break
        d = os.path.dirname(d)
    return False


def clip(text, lines=25, chars=1800):
    """hook 출력은 짧아야 한다. 길면 2KB 프리뷰로 잘리는데 모델은 잘린 걸 모른다."""
    out = [ln for ln in text.strip().splitlines() if ln.strip()]
    if len(out) > lines:
        out = out[:lines] + [f"... (총 {len(out)}줄 중 {lines}줄만 표시)"]
    s = "\n".join(out)
    return s[:chars]


def remember(session, path):
    """Stop 게이트가 읽을 '이번 세션 변경 파일' 목록에 추가."""
    try:
        d = os.path.join(STATE_DIR, session or "nosession")
        os.makedirs(d, exist_ok=True)
        f = os.path.join(d, "files")
        if os.path.isfile(f):
            with open(f, encoding="utf-8") as fh:
                if path in fh.read().splitlines():
                    return
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(path + "\n")
    except Exception:
        pass


# ---------------- 언어별 검사 ----------------

def check_python(path, fmt_ok):
    ruff = tool("ruff")
    if not ruff:
        return None
    # 1) 구문오류 먼저. 깨진 파일은 포맷도 실패하므로 여기서 끝낸다.
    code, out = run([ruff, "check", "--select", "E9", "--no-cache", "--quiet", path])
    if code != 0 and out.strip():
        return f"Python 구문 오류 — {os.path.basename(path)}\n{clip(out)}"
    # 2) 옵트인한 프로젝트에서만 포맷 + 안전한 자동수정
    if fmt_ok:
        run([ruff, "format", "--no-cache", "--quiet", path])
        run([ruff, "check", "--fix", "--exit-zero", "--no-cache", "--quiet", path])
    return None


def check_shell(path):
    sc = tool("shellcheck")
    if not sc:
        return None
    try:  # shellcheck 은 sh/bash/dash/ksh 만 안다. zsh 는 SC1071 오탐이 된다.
        with open(path, encoding="utf-8", errors="ignore") as fh:
            first = fh.readline()
    except OSError:
        return None
    if "zsh" in first or not first.startswith("#!"):
        return None
    code, out = run([sc, "--severity=error", "--exclude=SC1071", "--format=gcc", path])
    if code != 0 and out.strip():
        return f"셸 스크립트 오류 — {os.path.basename(path)}\n{clip(out)}"
    return None


def check_web(path, fmt_ok):
    bi = tool("biome")
    if not bi or not fmt_ok:      # biome.json 이 없으면 조용히 건너뛴다
        return None
    run([bi, "check", "--write", "--no-errors-on-unmatched", path])
    code, out = run([bi, "check", "--no-errors-on-unmatched", "--diagnostic-level=error", path])
    if code != 0 and out.strip():
        return f"TS/JS 오류 — {os.path.basename(path)}\n{clip(out)}"
    return None


# ---------------- 본체 ----------------

def main():
    if os.environ.get("QUALITY_GATE_DISABLE"):
        return 0
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0                                    # 페이로드를 못 읽으면 통과

    # matcher 를 신뢰하지 않는다 — matcher 가 무시되거나 엉뚱한 도구에 발화한 사례가 있다
    if (payload.get("tool_name") or "") not in ("Edit", "Write", "NotebookEdit"):
        return 0
    if payload.get("agent_id"):                     # 서브에이전트에서는 돌지 않는다
        return 0

    ti = payload.get("tool_input") or {}
    tr = payload.get("tool_response") or {}
    raw = tr.get("filePath") or ti.get("file_path") or ""
    if not raw:
        return 0

    path = os.path.realpath(os.path.expanduser(raw))
    if not os.path.isfile(path) or not path.startswith(HOME):
        return 0
    if any(p in path for p in SKIP_PARTS):
        return 0

    remember(payload.get("session_id"), path)

    ext = os.path.splitext(path)[1].lower()
    force = os.environ.get("QUALITY_GATE_FORMAT") == "always"

    if ext == ".py":
        problem = check_python(path, force or opted_in(path, ("ruff.toml", ".ruff.toml"), "[tool.ruff"))
    elif ext in (".sh", ".bash"):
        problem = check_shell(path)
    elif ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        problem = check_web(path, force or opted_in(path, ("biome.json", "biome.jsonc")))
    else:
        return 0

    if not problem:
        return 0

    root = project_root(path) or os.path.dirname(path)
    log(f"BLOCK {os.path.relpath(path, HOME)} :: {problem.splitlines()[0]}")
    print(
        f"[quality-gate] {problem}\n"
        f"→ 위 오류를 고쳐 주세요. (프로젝트: {os.path.relpath(root, HOME)})",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:        # 게이트 버그가 작업을 막아선 안 된다
        log(f"훅 예외(통과 처리): {exc}")
        sys.exit(0)
