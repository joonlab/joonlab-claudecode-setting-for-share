#!/usr/bin/env python3
"""턴 종료 시점의 품질 확인 — 지금은 '관찰 모드'(차단하지 않음).

왜 Stop 시점이 필요한가
----------------------
편집 시점 게이트(quality-gate.py)는 구문오류만 본다. 그래서 이런 것들이 그냥 통과한다:

    · 쓰이지 않는 import, 정의만 하고 안 쓰는 변수
    · 타입 오류
    · Bash 로 sed/리다이렉션을 써서 고친 파일 (Edit 도구를 안 거쳐 편집 훅이 발화하지 않음)

턴이 끝나는 시점은 "중간 상태"가 더 이상 정당화되지 않는 유일한 지점이라, 전체 룰셋을 적용해도
오탐이 나지 않는다.

관찰 모드인 이유 (2026-07-29 결정)
--------------------------------
Stop 훅으로 turn 을 차단하면 루프가 날 수 있고, 이 환경은 그 조건을 이미 갖고 있다:

    · Stop 훅이 이미 2개(stop-notify.sh, orca) + StopFailure 1개
    · UserPromptSubmit 훅이 4개 → 시스템 리마인더가 끼면 stop_hook_active 가 전파되지 않는
      알려진 버그의 트리거 조건
    · Agent Teams / run_in_background 상시 사용 → 백그라운드 대기를 '미완료'로 오판하면
      긴 루프가 난다

그래서 첫 2주는 **아무것도 차단하지 않고** 결과만 알린다. 로그에 would_block 카운터를 남기고,
실제로 얼마나 자주 차단하려 했을지를 데이터로 본 뒤에 전환을 결정한다.
차단 모드로 바꾸려면: SESSION_GATE_MODE=block

★관찰 1기 결과와 룰셋 교정 (2026-08-02)
--------------------------------------
7/29~8/02 실측: would_block 58 · clean 67 = **턴의 46%**. 그대로 차단으로 바꿨으면 절반이 막혔다.
원인을 파보니 지적 내용이 거의 전부 "버그"가 아니라 "스타일"이었다. 두 가지가 겹쳤다.

  ① TS/JS — `biome check` 는 린터 + **포매터 + assist(organizeImports)** 를 함께 돌린다.
     게이트가 잡은 21건이 대부분 import 정렬이었다. 게이트가 실제로 본 16개 파일 재측정:
         biome check  →  22건        biome lint  →  1건        (95% 감소)
  ② Python — `ruff check` 를 --select 없이 불렀는데, **ruff 0.16 부터 기본 룰셋이 넓어졌다.**
     설정 파일 문제가 아니다(--isolated 로도 동일). 같은 19개 파일 재측정:
         기본값 224건 (ISC004 77 · FURB167 35 · EXE001 17 …)
         E4,E7,E9,F  42건 (E702 세미콜론 27건 = 이 환경의 의도된 스타일)
         E9,F821,F811,F841,F401,B  →  **14건** (B023 루프변수 미바인딩 · F401 · B905 …)

그래서 룰셋을 **명시 고정**한다. 기본값에 기대면 도구가 올라갈 때마다 게이트 성격이 조용히 바뀐다.
--select 를 주면 프로젝트 설정의 select 는 무시되지만 exclude·per-file-ignores 는 그대로 존중된다.

**관찰 2기를 여기서 다시 시작한다.** 위 46% 는 폐기된 수치다 — 교정 후 재측정한 값으로만
차단 전환을 판단할 것. 판단에 필요한 것: would_block 비율과, 지적된 건이 실제로 고칠 값어치가
있었는지. 후자는 사람만 안다.

3중 루프 가드 (차단 모드 전환 대비, 지금도 동작)
---------------------------------------------
    ① stop_hook_active 가 true 면 즉시 통과 — 우리가 이미 한 번 되돌린 턴이다
    ② 백그라운드 작업이 돌고 있으면 통과 — '미완료' 오판 방지
    ③ 세션별 쿨다운 120초 + 연속 3회 상한 — ①이 전파되지 않는 버그에 대한 이중 방어

검사 대상은 '이번 세션에 편집한 파일'뿐
------------------------------------
프로젝트 전수 검사는 기존 에러까지 전부 끌고 와 수렴하지 않는다(하네스는 8회 연속 차단 후
그냥 턴을 끝낸다 — 그때까지의 비용은 이미 태워진 뒤다). quality-gate.py 가 적어 둔 목록만 본다.
파일이 30개를 넘으면 검사를 건너뛴다.

로그: ~/.claude/logs/session-quality-gate.log
끄기: SESSION_GATE_DISABLE=1        차단 모드: SESSION_GATE_MODE=block
"""

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
LOG = os.path.join(HOME, ".claude", "logs", "session-quality-gate.log")
STATE_DIR = os.path.join(HOME, ".claude", ".quality-gate")
COOLDOWN_SEC = 120
MAX_CONSECUTIVE = 3
MAX_FILES = 30

TOOLS = {
    "ruff": (os.path.join(HOME, ".local/bin/ruff"), "/opt/homebrew/bin/ruff"),
    "shellcheck": ("/opt/homebrew/bin/shellcheck", "/usr/local/bin/shellcheck"),
    "biome": ("/opt/homebrew/bin/biome",),
}


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {msg}\n")
    except Exception:
        pass


def tool(name):
    for p in TOOLS.get(name, ()):
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def run(argv, timeout=20):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception:
        return 0, ""


def session_dir(session):
    return os.path.join(STATE_DIR, session or "nosession")


def take_files(session):
    """이번 세션 변경 파일 목록을 읽고 비운다(다음 턴에 중복 검사하지 않도록)."""
    f = os.path.join(session_dir(session), "files")
    try:
        with open(f, encoding="utf-8") as fh:
            paths = [ln.strip() for ln in fh if ln.strip()]
        os.remove(f)
    except OSError:
        return []
    seen, out = set(), []
    for p in paths:
        if p not in seen and os.path.isfile(p):
            seen.add(p)
            out.append(p)
    return out


def loop_guard(session):
    """쿨다운 + 연속 차단 카운터. (통과해도 되는가, 카운터값)"""
    d = session_dir(session)
    os.makedirs(d, exist_ok=True)
    mark = os.path.join(d, "gate-mark")
    now = time.time()
    last, count = 0.0, 0
    try:
        with open(mark, encoding="utf-8") as fh:
            last_s, count_s = fh.read().split()
            last, count = float(last_s), int(count_s)
    except Exception:
        pass
    if now - last < COOLDOWN_SEC and count >= MAX_CONSECUTIVE:
        return False, count
    count = count + 1 if now - last < COOLDOWN_SEC else 1
    try:
        with open(mark, "w", encoding="utf-8") as fh:
            fh.write(f"{now} {count}")
    except Exception:
        pass
    return True, count


# 명시 고정 룰셋 — 도구 기본값에 기대지 않는다. 근거는 모듈 도크스트링의 '관찰 1기 결과'.
# 넓히거나 좁힐 때는 로그의 실파일로 재측정한 뒤 이 주석의 숫자를 갱신할 것.
RUFF_SELECT = "E9,F821,F811,F841,F401,B"   # 구문오류 · 미정의/중복정의 · 미사용 · bugbear


def inspect(paths):
    """파일별 문제 목록. 편집 시점(E9 만)보다는 넓되, 스타일은 보지 않는다."""
    problems = []
    ruff, sc, bi = tool("ruff"), tool("shellcheck"), tool("biome")

    pys = [p for p in paths if p.endswith(".py")]
    if pys and ruff:
        # concise = 한 줄에 1건. 기본 포맷보다 2.6배 짧다 — 훅 출력은 짧아야 한다.
        code, out = run([ruff, "check", "--no-cache", "--quiet", "--select", RUFF_SELECT,
                         "--output-format=concise", *pys])
        if code != 0 and out.strip():
            problems.append(("Python", out))

    shs = [p for p in paths if p.endswith((".sh", ".bash"))]
    if shs and sc:
        real = []
        for p in shs:
            try:
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    first = fh.readline()
                if first.startswith("#!") and "zsh" not in first:
                    real.append(p)
            except OSError:
                pass
        if real:
            code, out = run([sc, "--severity=warning", "--exclude=SC1071", "--format=gcc", *real])
            if code != 0 and out.strip():
                problems.append(("Shell", out))

    webs = [p for p in paths if p.endswith((".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"))]
    if webs and bi:
        # `check` 가 아니라 `lint` — check 는 포매터와 assist(organizeImports)까지 함께 돌려
        # import 정렬을 error 로 올린다. 이게 관찰 1기 TS/JS 소음의 95% 였다.
        code, out = run([bi, "lint", "--no-errors-on-unmatched", "--diagnostic-level=error", *webs])
        if code != 0 and out.strip():
            problems.append(("TS/JS", out))

    return problems


ISSUE_LINE = re.compile(r"^\S+:\d+:\d+:")           # ruff concise · shellcheck gcc 공통 형태
BIOME_FOUND = re.compile(r"^Found (\d+) error", re.M)  # biome 는 위 형태가 아니다


def count_issues(out):
    """건수. 못 세면 None 을 준다 — '0 건'으로 위장하지 않는다.

    관찰 1기에 TS/JS 가 계속 '?건' 으로 찍혔다. biome 출력이 `path:line:col rule` 뒤에
    유니코드 박스로 이어지는 형태라 ISSUE_LINE 이 한 줄도 못 맞췄기 때문이다.
    차단 전환을 판단하려고 만든 계측기가 정작 최대 소음원에 대해 눈이 멀어 있었다.
    """
    n = sum(1 for ln in out.splitlines() if ISSUE_LINE.match(ln.strip()))
    if n:
        return n
    found = BIOME_FOUND.findall(out)
    if found:
        return sum(int(x) for x in found)
    return None


def summarize(problems):
    """systemMessage 에 쓸 건수 요약. 차단 전환을 판단할 데이터라 정확해야 한다."""
    counts = []
    for lang, out in problems:
        n = count_issues(out)
        counts.append(f"{lang} {n}건" if n is not None else f"{lang} 건수측정불가")
    return " · ".join(counts)


def main():
    if os.environ.get("SESSION_GATE_DISABLE"):
        return 0
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    # 가드 ① — 우리가 이미 되돌린 턴이면 다시 개입하지 않는다
    if payload.get("stop_hook_active"):
        return 0
    if payload.get("agent_id"):
        return 0

    # 가드 ② — 백그라운드 작업 대기 중을 '미완료'로 오판하지 않는다
    for t in payload.get("background_tasks") or []:
        if (t or {}).get("status") == "running":
            return 0

    session = payload.get("session_id")
    paths = take_files(session)
    if not paths:
        return 0
    if len(paths) > MAX_FILES:
        log(f"skip: 변경 파일 {len(paths)}개 > 상한 {MAX_FILES}")
        return 0

    problems = inspect(paths)
    if not problems:
        log(f"clean: {len(paths)}개 파일 통과")
        return 0

    # 가드 ③ — 쿨다운·연속 상한
    allowed, count = loop_guard(session)
    summary = summarize(problems)
    detail = "\n\n".join(f"[{lang}]\n{out.strip()[:1200]}" for lang, out in problems)
    mode = os.environ.get("SESSION_GATE_MODE", "observe")

    if mode != "block" or not allowed:
        why = "관찰 모드" if mode != "block" else f"루프 가드 발동(연속 {count}회)"
        log(f"would_block[{why}] files={len(paths)} :: {summary}\n{detail}")
        json.dump({"systemMessage": f"🔎 품질 확인: {summary} "
                                    f"(관찰 모드 — 차단하지 않음, 상세는 "
                                    f"~/.claude/logs/session-quality-gate.log)"}, sys.stdout)
        sys.stdout.write("\n")
        return 0

    log(f"BLOCK files={len(paths)} count={count} :: {summary}")
    json.dump({
        "decision": "block",
        "reason": f"[session-quality-gate] 이번 턴에 수정한 파일에서 문제가 남아 있습니다.\n\n"
                  f"{detail}\n\n→ 위 항목을 정리한 뒤 마무리해 주세요.",
    }, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        log(f"훅 예외(통과 처리): {exc}")
        sys.exit(0)
