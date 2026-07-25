#!/bin/zsh
# cmux-spin-guard.sh — cmux 메인 UI 스레드 CPU 무한스핀(hang) 조기경보
#
# 배경: 2026-07-20 cmux 0.64.19에서 SwiftUI 메인스레드가 리스트 레이아웃
#       (LazySubviewPlacements.placeSubviews)을 무한 재계산하며 CPU 100%(state R)로
#       35분간 스핀 → 앱 not responding + footprint 9.3GB까지 누수. memory-guard는
#       "메모리" 신호(free/compressor/wired)만 봐서 이 "CPU 스핀"은 못 잡았음.
#       이 가드는 그 사각지대를 메운다. 상세: PKM 13_Troubleshooting cmux hang 기록.
# 등록: ~/Library/LaunchAgents/com.joonlab.cmux-spin-guard.plist (30초 간격)
#
# 정책: 자동 kill 하지 않음(memory-guard와 동일). "조기 알림 + 로그"만. 재시작은 사람이 판단.

LOG="$HOME/.claude/logs/cmux-spin-guard.log"
CNTF="$HOME/.claude/logs/cmux-spin-guard.count"
mkdir -p "$HOME/.claude/logs"

TH_CPU=90     # %CPU 상한 (스핀 = 한 코어 완전 점유 ~100%)
TH_HITS=4     # 연속 초과 횟수 (30초 x 4 = 2분 지속 시 알림). 워크스페이스 복원 스파이크(~15초)는 무시.

# --- 메인 cmux(GUI) 프로세스만 측정 (Resources/bin 헬퍼는 제외) ---
LINE=$(/bin/ps -Ao pid,stat,%cpu,rss,comm | /usr/bin/grep 'MacOS/cmux' | /usr/bin/grep -v grep | /usr/bin/head -1)
PID=$(echo "$LINE"  | /usr/bin/awk '{print $1}')
STAT=$(echo "$LINE" | /usr/bin/awk '{print $2}')
CPU=$(echo "$LINE"  | /usr/bin/awk '{print int($3)}')
RSS_GB=$(echo "$LINE" | /usr/bin/awk '{printf "%.1f",$4/1048576}')
TS=$(date '+%F %T')

# cmux 미실행 시 카운터 리셋 후 종료
if [ -z "$PID" ]; then
  echo 0 > "$CNTF"
  echo "$TS ok cmux-not-running" >> "$LOG"
  exit 0
fi

CNT=$(cat "$CNTF" 2>/dev/null || echo 0)
if [ "${CPU:-0}" -ge "$TH_CPU" ]; then
  CNT=$((CNT+1))
else
  CNT=0
fi
echo "$CNT" > "$CNTF"

if [ "$CNT" -ge "$TH_HITS" ]; then
  SUSTAIN=$(( CNT * 30 ))
  MSG="cmux(pid $PID) CPU ${CPU}% ${SUSTAIN}초 지속(state $STAT, RSS ${RSS_GB}G) — UI 무한스핀 의심"
  echo "$TS ⚠️ $MSG" >> "$LOG"
  # 최초 임계 도달 시 + 이후 8체크(4분)마다만 재알림 (스팸 방지)
  if [ $(( (CNT - TH_HITS) % 8 )) -eq 0 ]; then
    /usr/bin/osascript -e "display notification \"$MSG. iTerm에서 kill -QUIT $PID 로 hang리포트 남기고 재시작 권장(0.64.20 업데이트 확인)\" with title \"⚠️ cmux 스핀 경고\" sound name \"Basso\"" 2>/dev/null
  fi
else
  echo "$TS ok cpu=${CPU}% stat=$STAT rss=${RSS_GB}G cnt=$CNT" >> "$LOG"
fi

# 로그 회전 (2000줄 초과 시 최근 1000줄만 유지)
if [ -f "$LOG" ] && [ "$(/usr/bin/wc -l < "$LOG")" -gt 2000 ]; then
  /usr/bin/tail -1000 "$LOG" > "$LOG.tmp" && /bin/mv "$LOG.tmp" "$LOG"
fi
