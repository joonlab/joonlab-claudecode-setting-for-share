#!/bin/bash
# SessionStart hook — 주간 리뷰 리마인더
# 마지막 주간 회고 노트가 7일을 넘었으면 세션 시작 시 알린다.
# 회고 노트를 두는 폴더를 아래 REVIEW_DIR 로 지정하세요 (환경변수로 덮어쓰기 가능).
REVIEW_DIR="${CLAUDE_REVIEW_DIR:-$HOME/notes/reviews}"
[ -d "$REVIEW_DIR" ] || exit 0
LATEST=$(ls -t "$REVIEW_DIR"/weekly_*.md 2>/dev/null | head -1)
if [ -z "$LATEST" ]; then
  echo "⏰ 주간 리뷰 기록이 아직 없습니다 — /weekly-review 실행을 권장합니다."
else
  AGE=$(( ( $(date +%s) - $(stat -f %m "$LATEST") ) / 86400 ))
  [ "$AGE" -ge 7 ] && echo "⏰ 마지막 주간 리뷰가 ${AGE}일 전입니다 — /weekly-review 실행을 권장합니다."
fi
exit 0
