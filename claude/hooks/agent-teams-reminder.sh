#!/bin/bash

# UserPromptSubmit hook - Agent Teams 강제 규칙 알림
# 트리거: 사용자 프롬프트에 "agent team(s)" 키워드 (대소문자 무시) 감지 시
# 예외: "subagent" 키워드가 함께 있으면 스킵 (사용자가 명시적으로 subagent 지정)

input=$(cat)
prompt=$(echo "$input" | jq -r '.prompt // empty')

# 키워드 매칭: "agent team" 또는 "agent teams" (대소문자 무시, 공백 1개 이상)
if echo "$prompt" | grep -iqE "agent[[:space:]]+teams?"; then
  # subagent 명시 시 알림 스킵
  if echo "$prompt" | grep -iqE "subagent|서브에이전트"; then
    exit 0
  fi

  cat <<'EOF'

⚠️ AGENT TEAMS 강제 규칙 알림 (트리거: "agent teams" 키워드 감지)

이 작업은 반드시 TeamCreate 기반 Agent Teams로 수행해야 합니다.
Agent 도구 단독 호출(병렬 subagent 패턴) 금지.

표준 워크플로우:
1. TeamCreate({ team_name, description }) - 팀 생성
2. TaskCreate × N - 작업을 task list에 등록
3. Agent({ team_name, name, subagent_type }) × N (병렬 호출) - 팀원 합류
4. TaskUpdate({ owner }) - 각 팀원에게 작업 할당
5. 팀원들이 SendMessage로 진행상황·의사결정 공유하며 협업
6. 메인 Claude는 팀 lead로 조율 (블로커 해소·완료 확인)
7. 완료 후 SendMessage(shutdown_request) → TeamDelete

이 알림을 무시하지 마세요. 사용자가 명시적으로 "subagent"를 지정하지 않은 한 Agent Teams 패턴이 강제됩니다.

EOF
fi
