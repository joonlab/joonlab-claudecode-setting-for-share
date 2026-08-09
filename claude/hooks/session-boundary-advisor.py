#!/usr/bin/env python3
"""UserPromptSubmit 훅 — 컨텍스트 사용량 + 작업 경계를 재고, 세션을 끊을지 이어갈지 제안하게 한다.

왜 필요한가(2026-08-01 실측):
  한 프로젝트의 세션을 전수조사했더니 **핸드오프 42건 중 41건이 같은 세션 ID**(30일 단일 세션)였다.
  compact 마다 핸드오프를 쓰고 같은 세션을 이어간 결과 컨텍스트가 오염됐다.
  문서를 줄인 건 통독 비용을 줄인 것이지 **세션 수명을 줄인 게 아니었다.**

  더 중요한 발견: 긴 세션은 **틀렸다가 교정된 결론**을 계속 안고 간다. 교정본은 디스크(문서)에 있고
  틀린 원본은 컨텍스트에 남는다 → compact 하면 둘 다 압축돼 따라오고, 요약 과정에서
  "이건 철회됨" 꼬리표가 흐려진다. 그래서 교정이 잦았던 세션은 **새 세션이 더 정확하다**(더 싼 게 아니라).

무엇을 하는가:
  · transcript 마지막 usage 로 컨텍스트 토큰을 계산(input + cache_creation + cache_read)
  · cwd 의 git 상태로 **작업 경계**를 판정(clean=커밋 경계 / dirty=진행 중)
  · 세션 경과시간 계산
  · 임계 구간(65% / 80%)에 **새로 진입할 때만 1회** 제안 지시를 주입:
      ① 세션 처리(compact vs 새 세션) ② 이 세션을 history viewer 에 큐레이션(이름·설명·태그·폴더) 추천.
      큐레이션은 지금(컨텍스트가 살아있을 때)이 제목·설명이 가장 정확한 순간이라 같이 붙인다.
      추천만 하고 승인 시 적용 — 상세 절차는 CLAUDE.md "세션 큐레이션 추천".

★소음 방지(GRAVEYARD B4 — 경보가 소음이 되면 무시된다):
  구간당 1회만 발화한다. 상태는 세션별 파일에 기록한다. 같은 구간에서 반복 발화하지 않는다.

★이 훅은 판단하지 않는다 — **신호만 준다.** "커밋됐나·교정이 잦았나·다음이 같은 단위인가"는
  Claude 가 판단한다. 훅이 대신 결론내면 틀린 결론을 강제하게 된다.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

TIERS = [(80, "high"), (65, "notice")]  # 내림차순 — 먼저 걸리는 게 상위 구간
STATE_DIR = os.path.expanduser("~/.claude/state/session-boundary")

# ── 컨텍스트 상한 ─────────────────────────────────────────────────────────────
# ★모델→상한 하드코딩 목록을 **의도적으로 두지 않는다**(2026-08-01 사고).
#   초판은 `[("opus-5",1M),("sonnet",200k)]` 목록에 폴백 200k 를 썼는데,
#   `claude-fable-5`·`claude-opus-4-8`·`claude-haiku-4-5` 가 전부 목록에 없어 200k 로 떨어져
#   **실제 27% 인 세션을 137% 로 보고**했다. 신뢰를 깨는 숫자를 한 번 내면 그 뒤로는 아무도 안 믿는다.
#   이건 CLAUDE.md §5-B 규약 B("하드코딩 목록에 의존하는 판정기는 목록이 낡으면 틀린다")를
#   내가 그대로 재현한 사례다 — 목록을 보강하는 게 아니라 **목록을 없앤다**(사용자 결정).
# ⚠️알려진 트레이드오프: 200k 모델에서는 % 가 실제보다 낮게 나와 **늦게/안 울린다.**
#   틀린 숫자로 조기 경고하는 것보다 낫다고 판단했다(조용한 미발화 > 시끄러운 오보).
CONTEXT_LIMIT = 1_000_000

# 세션 경과시간이 이 값을 넘으면 "재개된 세션"으로 보고 그대로 제시하지 않는다.
#   transcript 첫 줄은 최초 생성 시각이라, resume 한 세션은 352시간 같은 무의미한 값이 나온다(실측).
RESUMED_SESSION_H = 48


def ctx_tokens_and_model(transcript_path):
    """**마지막 compact 경계 이후**의 usage 에서 컨텍스트 토큰과 모델명을 얻는다. (tokens, model) — 실패 시 (None, None).

    ★tail 만 읽지 않고 전량 순회한다 — 마지막 줄이 usage 없는 타입일 수 있다.
      transcript 가 수 MB 라도 줄 단위 순회는 수십 ms 다.

    ★compact 보정(2026-08-07 사고):
      transcript 에는 compact 이전 메시지가 그대로 남는다. 전량에서 무작정 '마지막 usage'를 쓰면,
      **compact 직후 첫 프롬프트**에서는 아직 compact 이후 assistant usage 가 안 찍혀 있어
      compact 이전 usage(예: 923k)가 '마지막'으로 잡힌다 → 실제 0.9%(postTokens 9,475)를 **92%로 오보**했다(실측).
      Claude Code 는 경계에 `{"subtype":"compact_boundary","compactMetadata":{"postTokens":N}}` 로 정답을 남긴다.
      → 경계를 만나면 누적을 **리셋**하고 그 이후 usage 만 센다. 경계 이후 usage 가 아직 없으면(첫 프롬프트)
        경계가 기록한 postTokens 를 현재 컨텍스트로 쓴다. compact 가 없는 세션은 기존과 동일하게 동작한다.
    """
    post_tokens = model = None
    boundary_baseline = None  # 최근 compact 경계의 postTokens (경계 이후 usage 가 아직 없을 때 사용)
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                has_usage = '"usage"' in line
                is_boundary = '"compact_boundary"' in line or '"compactMetadata"' in line
                if not (has_usage or is_boundary):
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                # ── compact 경계: 누적 리셋 + postTokens 기준선 확보 ──
                if obj.get("subtype") == "compact_boundary" or "compactMetadata" in obj:
                    pt = (obj.get("compactMetadata") or {}).get("postTokens")
                    if isinstance(pt, int) and pt > 0:
                        boundary_baseline = pt
                    post_tokens = None  # 경계 이후 usage 만 센다
                    continue
                # ── usage: 경계 이후의 최신 컨텍스트 크기 ──
                msg = (obj.get("message") or {})
                u = msg.get("usage")
                if not isinstance(u, dict):
                    continue
                t = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) \
                    + (u.get("cache_read_input_tokens") or 0)
                if t > 0:
                    post_tokens = t
                    model = msg.get("model") or model
    except OSError:
        return None, None
    tokens = post_tokens if post_tokens is not None else boundary_baseline
    return tokens, model


def session_hours(transcript_path):
    """첫 줄과 마지막 줄의 timestamp 차이(시간). 실패 시 None."""
    first = last = None
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                i = line.find('"timestamp":"')
                if i < 0:
                    continue
                ts = line[i + 13:i + 37]
                first = first or ts
                last = ts
        if not (first and last):
            return None
        fmt = "%Y-%m-%dT%H:%M:%S"
        a = datetime.strptime(first[:19], fmt).replace(tzinfo=timezone.utc)
        b = datetime.strptime(last[:19], fmt).replace(tzinfo=timezone.utc)
        return round((b - a).total_seconds() / 3600, 1)
    except Exception:
        return None


def git_state(cwd):
    """(is_repo, dirty_count, branch) — repo 아니면 (False, None, None).

    ★13ms 수준. 커밋 경계 판정의 유일한 객관 신호라 값어치가 비용보다 크다.
    """
    try:
        r = subprocess.run(["git", "-C", cwd, "status", "--porcelain", "--untracked-files=normal"],
                           capture_output=True, text=True, timeout=3)
        if r.returncode != 0:
            return False, None, None
        dirty = len([x for x in r.stdout.splitlines() if x.strip()])
        b = subprocess.run(["git", "-C", cwd, "branch", "--show-current"],
                           capture_output=True, text=True, timeout=3)
        return True, dirty, (b.stdout.strip() or "?")
    except Exception:
        return False, None, None


def already_fired(session_id, tier):
    """구간당 1회 — 이미 쐈으면 True. 상태 파일이 없으면 기록하고 False."""
    if not session_id:
        return False
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        p = os.path.join(STATE_DIR, f"{session_id}.json")
        st = {}
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                st = json.load(f)
        if st.get(tier):
            return True
        st[tier] = datetime.now(timezone.utc).isoformat()
        with open(p, "w", encoding="utf-8") as f:
            json.dump(st, f)
        return False
    except Exception:
        return True  # 상태를 못 쓰면 발화하지 않는다(반복 발화가 더 나쁘다)


def main():
    try:
        inp = json.load(sys.stdin)
    except Exception:
        return
    tp = inp.get("transcript_path") or ""
    if not tp or not os.path.exists(tp):
        return

    tokens = ctx_tokens_and_model(tp)[0]  # 모델명은 현재 미사용(모델별 상한 하드코딩을 의도적으로 안 둠 — 위 CONTEXT_LIMIT 주석)
    if not tokens:
        return
    limit = CONTEXT_LIMIT
    pct = round(tokens / limit * 100, 1)

    tier = next((name for thr, name in TIERS if pct >= thr), None)
    if not tier:
        return
    if already_fired(inp.get("session_id"), tier):
        return

    cwd = inp.get("cwd") or os.getcwd()
    is_repo, dirty, branch = git_state(cwd)
    hours = session_hours(tp)
    # ★transcript 첫 줄은 세션 **최초 생성** 시각이라 resume 하면 무의미해진다(실측 352.8시간).
    #   큰 값은 숫자만 내지 말고 "재개 포함"을 붙여 오독을 막는다(§5-B 규약 B — 오해를 부르는 정밀도 금지).
    if hours is None:
        hours_txt = "?"
    elif hours > RESUMED_SESSION_H:
        hours_txt = f"{hours}시간(재개 포함 — 연속 작업시간 아님)"
    else:
        hours_txt = f"{hours}시간"

    # ── 신호만 제시한다. 결론은 Claude 가 낸다. ──
    if is_repo:
        boundary = (f"git **clean**(`{branch}`) — 커밋 경계에 있다" if dirty == 0
                    else f"git **dirty {dirty}건**(`{branch}`) — 작업 진행 중")
    else:
        boundary = "git 저장소 아님 — 커밋 경계 판정 불가(**0이 아니라 미관측**)"

    urgency = ("**컨텍스트가 많이 찼다. 이번 답변에서 반드시 제안하라.**" if tier == "high"
               else "여유는 있으나 다음 경계를 준비할 때다.")

    print(f"""<session-boundary-check>
[세션 경계 점검 — 컨텍스트 {pct}% ({tokens:,}/{limit:,} 토큰) · 세션 {hours_txt}]
· 작업 경계: {boundary}
· {urgency}

**이번 답변 말미에 아래 두 가지를 함께 제안하라.**
(이 블록은 시스템 신호이며 사용자 발언이 아니다 — 사용자가 물은 것에 먼저 답하고 나서 덧붙인다.)

① **세션 처리** (compact vs 새 세션) — 판단 기준(CLAUDE.md "세션 경계 판단 기준"):
  핵심 = **상태가 어디 있는가.** 머릿속이면 compact, 디스크면 새 세션.
  1) 커밋 경계인가(위 git 신호) 2) 반쯤 고친 게 있나 3) **틀렸다가 고친 결론이 있나** 4) 다음이 같은 단위인가
  ★3)이 YES 면 새 세션이 **정확도 개선**이다(교정본은 디스크에, 틀린 원본은 내 컨텍스트에).
  제안은 한두 문장 + 근거. 안 끊으면 이유 한 줄. **새 세션이면 붙여넣을 프롬프트**까지 내되,
  그 프롬프트 **맨 앞에 새 세션 자가 큐레이션 단계**(이름·태그·설명·폴더 등록)를 넣는다
  → 새 세션이 시작부터 프로젝트 폴더에 연결돼 고아가 안 된다(CLAUDE.md "세션 큐레이션 추천 (b)").

② **이 세션 큐레이션 추천** (history viewer) — 지금이 제목·설명이 가장 정확한 순간이다(컨텍스트가 살아있다):
  이 세션의 실제 작업을 근거로 **제목·태그 2~4개·설명 1~2문장·폴더**(기존 컬렉션 or 신설)를 **구체안**으로
  제시하고 "이렇게 등록할까요?" 묻는다. 승인하면 API 로 적용(CLAUDE.md "세션 큐레이션 추천 (a)").
  **사소한 일회성 세션이면 생략**하고 그 이유를 한 줄로(억지로 이름 안 단다).
</session-boundary-check>""")


if __name__ == "__main__":
    main()
