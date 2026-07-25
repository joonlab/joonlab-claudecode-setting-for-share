#!/bin/bash
# 주간 리뷰 리마인더 (AKM L2 개선 2026-07-18) — 최신 위클리 노트 7일 초과 시 알림
LATEST=$(ls -t "$HOME/PKM/15_Reviews"/weekly_*.md 2>/dev/null | head -1)
if [ -z "$LATEST" ]; then
  echo "⏰ 주간 리뷰 기록이 아직 없습니다 — /weekly-review 실행을 권장합니다 (AKM L2)."
else
  AGE=$(( ( $(date +%s) - $(stat -f %m "$LATEST") ) / 86400 ))
  [ "$AGE" -ge 7 ] && echo "⏰ 마지막 주간 리뷰가 ${AGE}일 전입니다 — /weekly-review 실행을 권장합니다 (AKM L2)."
fi
exit 0
