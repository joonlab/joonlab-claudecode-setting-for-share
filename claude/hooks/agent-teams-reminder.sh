#!/bin/bash
#
# UserPromptSubmit hook — 다중 에이전트 작업 라우팅 안내
#
# 2026-08-02 재작성 이유
# ----------------------
# 이 훅은 원래 "TeamCreate 로 팀을 만들고 TeamDelete 로 지워라"는 7단계 워크플로를
# 주입했다. 그런데 TeamCreate/TeamDelete 는 현재 도구 목록에 없다(v2.1.220 확인).
# Agent 의 team_name 은 "Deprecated; ignored. The session has a single implicit team",
# TeammateIdle/TaskCompleted 훅의 team_name 도 @deprecated 다.
# 즉 존재하지 않는 도구를 부르라고 매번 지시하고 있었다 — 병렬 작업마다 혼선의 원인.
#
# 팀 기능이 사라진 게 아니라 "팀을 만들고 지우는 API"가 사라졌다. 세션에 암묵 팀이
# 하나 있고, Agent({name}) 로 스폰하면 거기 자동 합류한다.
#
# 그래서 이제는 "무조건 팀"이 아니라 **작업 성격에 맞는 갈래를 고르라**고 안내한다.
# 정본은 ~/.claude/CLAUDE.md 의 "병렬 Agent 작업 규칙 — 4갈래 라우팅" 절이다.
# 둘 중 하나만 고치면 다시 어긋난다. 같이 고칠 것.

set -u

input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // empty' 2>/dev/null)
[ -z "$prompt" ] && exit 0

# 트리거: 팀/병렬 협업을 뜻하는 표현. 예전 훅은 "agent team" 문자열만 봤는데,
# CLAUDE.md 는 "병렬·동시에·분담" 까지 대상으로 잡고 있어 범위가 어긋나 있었다.
if ! printf '%s' "$prompt" | grep -iqE "agent[[:space:]]*teams?|에이전트[[:space:]]*팀|병렬|동시에|분담|나눠서[[:space:]]*작업|협업해|swarm|팀으로"; then
  exit 0
fi

# 에이전트 문맥이 아니면 조용히 통과 — "병렬"은 코드·데이터 처리에서도 흔한 단어라
# 이 확인이 없으면 관련 없는 프롬프트마다 발화한다.
if ! printf '%s' "$prompt" | grep -iqE "agent|에이전트|워크플로|workflow|팀|team|worktree"; then
  exit 0
fi

# 사용자가 갈래를 이미 지정했으면 안내가 불필요하다.
if printf '%s' "$prompt" | grep -iqE "subagent|서브에이전트|Agent 도구로|worktree|워크트리"; then
  exit 0
fi

cat <<'EOF'

[다중 에이전트 라우팅 — CLAUDE.md "4갈래 라우팅" 절]

무엇을 쓸지는 "무엇이 재사용되는가"로 정한다:

  곁가지 조사·검색, 결과만 필요   → Agent 서브에이전트 (토큰 최저, 기본값)
  오케스트레이션 자체를 재사용     → Dynamic Workflows (같은 세션에서 재개 가능)
  워커끼리 진짜 토론이 필요        → Agent({name}) + SendMessage  ← 암묵 팀에 자동 합류
  같은 파일을 동시에 수정          → isolation: "worktree"

TeamCreate / TeamDelete 는 존재하지 않는다. 팀을 쓸 때도 생성·삭제 단계는 없다:
  TaskCreate xN → Agent({name,...}) xN (한 메시지에 병렬) → TaskUpdate({owner}) → SendMessage

주의
- 기본값은 서브에이전트다. 멀티에이전트는 단일 대화 대비 약 15배 토큰을 쓴다.
- 분해는 문제가 아니라 컨텍스트 경계로. 구현/테스트/리뷰로 쪼개면 핸드오프마다 손실.
- 읽기는 병렬화하고, 최종 종합·집필은 한 에이전트가 한 번에.
- 동시 스폰은 4~8개까지 (2026-06-19 OOM 커널패닉 5회).
- Workflow 도구는 사용자가 명시적으로 요청했을 때만.

EOF
exit 0
