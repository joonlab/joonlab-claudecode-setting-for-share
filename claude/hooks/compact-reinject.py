#!/usr/bin/env python3
"""PostCompact + UserPromptSubmit 2단 — 압축 직후 '무엇이 날아갔는지'를 한 번 확인시킨다.

왜 2단인가 (v2.1.220 계약 실측, 2026-08-02)
------------------------------------------
PostCompact 훅은 컨텍스트를 주입할 수 없다. 바이너리의 hookSpecificOutput 스키마에
PostCompact 가 **아예 없다** — additionalContext 를 지원하는 이벤트는 PreToolUse ·
PostToolUse · UserPromptSubmit · SessionStart · Stop · SubagentStop 등이고
PostCompact 는 그 목록 밖이다. PostCompact 가 낼 수 있는 건 systemMessage(사용자용 경고)뿐.

그래서 PostCompact 는 **플래그만 남기고**, 이미 등록돼 있는 UserPromptSubmit 이
다음 턴에 그 플래그를 읽어 1회 주입하고 지운다. 새 프로세스도 새 데몬도 없다.

무엇을 재주입하는가 — CLAUDE.md 복사가 아니다
--------------------------------------------
흔한 오해: "compact 하면 규칙이 날아가니 규칙을 다시 넣자."
**틀렸다.** CLAUDE.md 와 메모리는 시스템 프롬프트/시스템 리마인더로 매 요청 재주입되므로
압축을 견딘다. 압축이 실제로 잃는 건 **대화 안에만 있던 것**이다:

    · 사용자가 이 세션에서 명시적으로 금지·철회한 것
      (교정본은 디스크에, 틀린 원본은 컨텍스트에 → 요약되며 '철회됨' 꼬리표가 흐려진다)
    · 이미 시도했다 실패한 접근 목록 ("이것도 아니고, 저것도 아니고")
    · 미완료 작업이 정확히 어디서 멈췄는지

그래서 규칙을 다시 읽히는 대신 **요약에 근거가 없는 것을 추정하지 말라**고 지시한다.
근거 없이 그럴듯하게 이어붙이는 것이 fail-plausible 이고, 크래시보다 위험하다.

덤 — session-boundary-advisor 의 사각 하나를 같이 메운다
------------------------------------------------------
그 훅은 구간(65%/80%)당 1회만 발화하고 상태를 세션 파일에 남긴다. 그런데 compact 하면
컨텍스트 % 가 뚝 떨어지므로, 다시 차올라도 '이미 쐈음' 이라 **세션 전체에서 최대 2회**만
울린다. compact 42회짜리 세션에서 신호가 2번이면 없는 것과 같다.
→ PostCompact 가 **같은 상태 파일의 구간 플래그를 지워** 재무장시킨다. 상태 파일을 공유하므로
   메커니즘이 늘지 않는다.

사용
----
    PostCompact:       compact-reinject.py --postcompact
    UserPromptSubmit:  compact-reinject.py --userpromptsubmit

끄기: COMPACT_REINJECT_DISABLE=1
"""
import json
import os
import sys
from datetime import datetime, timezone

# session-boundary-advisor.py 와 **같은** 디렉토리·같은 파일을 쓴다. 갈라놓으면 두 훅이
# 서로의 상태를 모른 채 각자 발화한다.
STATE_DIR = os.path.expanduser("~/.claude/state/session-boundary")
TIER_KEYS = ("high", "notice")   # advisor 가 쓰는 구간 플래그. compact 후 재무장 대상.

# CLAUDE.md "세션 경계 판단 기준" — 한 작업 단위에 compact 3회 이상이면 단위가 너무 크다는 신호.
COMPACT_SPLIT_HINT = 3


def read_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def write_state(path, st):
    """원자적 교체. 훅이 중간에 죽어도 상태 파일이 깨지지 않는다."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, path)


def state_path(sid):
    os.makedirs(STATE_DIR, exist_ok=True)
    return os.path.join(STATE_DIR, f"{sid}.json")


def on_postcompact(inp):
    sid = inp.get("session_id")
    if not sid:
        return
    p = state_path(sid)
    st = read_state(p)
    st["compacts"] = int(st.get("compacts") or 0) + 1
    st["pending_reinject"] = {
        "trigger": inp.get("trigger") or "?",
        "summary_chars": len(inp.get("compact_summary") or ""),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    for k in TIER_KEYS:          # 경계 신호 재무장 — 위 도크스트링의 '덤' 참조
        st.pop(k, None)
    write_state(p, st)


def on_userpromptsubmit(inp):
    sid = inp.get("session_id")
    if not sid:
        return
    p = state_path(sid)
    st = read_state(p)
    pend = st.get("pending_reinject")
    if not pend:
        return

    st.pop("pending_reinject", None)          # 1회만. 먼저 지우고 출력한다 —
    write_state(p, st)                        # 출력 중 죽어도 매 턴 반복되지 않도록.

    n = int(st.get("compacts") or 1)
    trigger = "자동" if pend.get("trigger") == "auto" else "수동"
    chars = pend.get("summary_chars") or 0

    split = ""
    if n >= COMPACT_SPLIT_HINT:
        split = (f"\n★이 세션 {n}번째 압축이다. CLAUDE.md 의 강제 종료 신호 3번"
                 f"(\"한 단위에 compact {COMPACT_SPLIT_HINT}회 이상 = 단위가 너무 크다\")에 해당한다."
                 f"\n  중간 커밋 지점을 찾아 단위를 쪼갤 수 있는지 이번 답변에서 한 줄로 제안하라.")

    print(f"""<post-compact-check>
[컨텍스트 압축됨 — {trigger} · 이 세션 {n}회째 · 요약 {chars:,}자]

CLAUDE.md·메모리는 매 요청 재주입되므로 그대로 살아 있다. **압축이 잃은 것은 대화 안에만 있던 것**이다:
  · 사용자가 이 세션에서 금지하거나 철회한 것 (요약되며 "철회됨" 꼬리표가 가장 먼저 흐려진다)
  · 이미 시도했다 실패한 접근
  · 미완료 작업이 정확히 어디서 멈췄는지

**다음 행동 전에:** 지금 하려는 일이 위 셋 중 하나에 걸리는데 근거가 요약에 없다면,
그럴듯하게 이어붙이지 말고 사용자에게 한 줄로 확인하라. 근거가 있으면 그냥 진행하라 —
이 블록은 확인 절차를 늘리라는 뜻이 아니라, **모르는 걸 아는 척하지 말라**는 뜻이다.{split}

(시스템 신호이며 사용자 발언이 아니다. 사용자가 물은 것에 먼저 답한다.)
</post-compact-check>""")


def main():
    if os.environ.get("COMPACT_REINJECT_DISABLE"):
        return
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        inp = json.load(sys.stdin)
    except Exception:
        return
    try:
        if mode == "--postcompact":
            on_postcompact(inp)
        elif mode == "--userpromptsubmit":
            on_userpromptsubmit(inp)
    except Exception:
        # 훅은 세션을 죽이지 않는다. 다만 조용히 삼키지 않고 stderr 로 남긴다
        # (stderr 는 컨텍스트에 안 들어가고 사용자 로그에만 남는다).
        print(f"[compact-reinject] {sys.exc_info()[1]!r}", file=sys.stderr)


if __name__ == "__main__":
    main()
