#!/bin/bash
# AskUserQuestion 도구 호출 검증 + PreToolUse 발화 실증 로깅
#
# 목적:
# 1. PreToolUse 훅이 스키마 검증보다 먼저 발화하는지 실증 (모든 호출을 로그)
# 2. questions 배열이 비었거나 누락된 경우 친절한 에러로 차단

LOG="$HOME/.claude/logs/askuserquestion-hook.log"
mkdir -p "$(dirname "$LOG")"

INPUT=$(cat)

# 모든 호출을 로그 (발화 여부 검증용)
{
    echo "===== $(date '+%Y-%m-%d %H:%M:%S') ====="
    echo "$INPUT" | jq '.' 2>/dev/null || echo "$INPUT"
    echo ""
} >> "$LOG"

TOOL=$(echo "$INPUT" | jq -r '.tool_name // ""')

# matcher로 이미 필터되지만 이중 안전장치
if [ "$TOOL" != "AskUserQuestion" ]; then
    exit 0
fi

# questions 배열 길이 확인
Q_COUNT=$(echo "$INPUT" | jq '(.tool_input.questions // []) | length' 2>/dev/null)
Q_COUNT=${Q_COUNT:-0}

if [ "$Q_COUNT" -eq 0 ]; then
    echo "[BLOCKED] questions missing or empty" >> "$LOG"
    cat >&2 <<'EOF'
AskUserQuestion was called without a valid `questions` array.

REQUIRED FORMAT:
{
  "questions": [
    {
      "question": "Your question text ending with ?",
      "header": "Short label (max 12 chars)",
      "options": [
        {"label": "Option A", "description": "What this means"},
        {"label": "Option B", "description": "What this means"}
      ],
      "multiSelect": false
    }
  ]
}

If you need a free-form answer (not structured choices),
just ask the user in plain text instead of calling AskUserQuestion.
EOF
    exit 2
fi

echo "[OK] questions count=$Q_COUNT" >> "$LOG"
exit 0
