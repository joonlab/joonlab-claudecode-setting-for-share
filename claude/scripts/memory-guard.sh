#!/bin/zsh
# memory-guard.sh — 메모리 압박 조기경보 (커널 watchdog 패닉 예방)
#
# 배경: 2026-06-19 하루 5회 watchdog 커널패닉. 직접원인=python3.12 62개가
#       합산 378GB 요구(128GB의 3배)→압축기 77GB·압축 3489만회 thrashing→
#       watchdogd 92초 미체크인→강제 리부팅. (무거운 cmux 세션 다수 동시운영 +
#       대량 서브에이전트/백그라운드 python 누적이 근본원인)
# 상세: ~/PKM/13_Troubleshooting/python_multisession-subagent-oom-panic_260619.md
# 등록: ~/Library/LaunchAgents/com.<본인식별자>.memory-guard.plist (60초 간격)
#
# 정책: 자동 kill 하지 않음(위험). "조기 알림 + 로그"만. 정리는 사람이 판단.

LOG="$HOME/.claude/logs/memory-guard.log"
PGSZ=16384   # Apple Silicon 페이지 크기 16KB

# --- 측정 ---
FREE_PCT=$(/usr/bin/memory_pressure 2>/dev/null | /usr/bin/awk -F': ' '/free percentage/{gsub(/%/,"",$2); print $2+0}')
COMP_PG=$(/usr/bin/vm_stat 2>/dev/null | /usr/bin/awk -F: '/occupied by compressor/{gsub(/[ .]/,"",$2); print $2+0}')
WIRED_PG=$(/usr/bin/vm_stat 2>/dev/null | /usr/bin/awk -F: '/wired down/{gsub(/[ .]/,"",$2); print $2+0}')
COMP_GB=$(( COMP_PG * PGSZ / 1073741824 ))
WIRED_GB=$(( WIRED_PG * PGSZ / 1073741824 ))
PYCNT=$(/usr/bin/pgrep -c -f python3.12 2>/dev/null || echo 0)
PYCNT311=$(/usr/bin/pgrep -c -f python3.11 2>/dev/null || echo 0)   # 2026-07-20 추가: Resemble Enhance venv(3.11) 사각지대

# --- 임계 (패닉 시점 compressor 77GB였음 → 50GB에서 미리 경고) ---
TH_FREE=12      # 여유 메모리 % 하한
TH_COMP=50      # 압축기 GB 상한
TH_PY=24        # python3.x 동시 인스턴스 상한(코어 18 초과 = 워커 폭주 신호)
TH_WIRED=60     # wired GB 상한 — GPU/Metal wired 폭주 조기포착(2026-07-20 Resemble Enhance MPS가 wired 90GB→WindowServer 굶김→watchdog 패닉. 당시 free는 14%로 12% 문턱을 안 넘겨 미탐지, wired만 유일 신호)

ALERT=0; MSG=""
[ "${FREE_PCT:-100}" -lt "$TH_FREE" ] && { ALERT=1; MSG="여유 ${FREE_PCT}%"; }
[ "${COMP_GB:-0}"   -gt "$TH_COMP" ]  && { ALERT=1; MSG="${MSG:+$MSG · }압축기 ${COMP_GB}GB"; }
[ "${WIRED_GB:-0}"  -gt "$TH_WIRED" ] && { ALERT=1; MSG="${MSG:+$MSG · }wired ${WIRED_GB}GB(GPU/Metal 폭주?)"; }
[ "${PYCNT:-0}"     -gt "$TH_PY"   ]  && { ALERT=1; MSG="${MSG:+$MSG · }python3.12 ${PYCNT}개"; }
[ "${PYCNT311:-0}"  -gt "$TH_PY"   ]  && { ALERT=1; MSG="${MSG:+$MSG · }python3.11 ${PYCNT311}개(PyTorch?)"; }

TS=$(date '+%F %T')
if [ "$ALERT" = "1" ]; then
  TOP=$(/bin/ps -axo rss=,ucomm= 2>/dev/null | /usr/bin/sort -rn | /usr/bin/head -5 \
        | /usr/bin/awk '{printf "%.1fG:%s ",$1/1048576,$2}')
  echo "$TS ⚠️ $MSG | py312=${PYCNT} py311=${PYCNT311} wired=${WIRED_GB}G comp=${COMP_GB}G | top5: $TOP" >> "$LOG"
  /usr/bin/osascript -e "display notification \"$MSG. 무거운 세션·PyTorch(Resemble Enhance)·서브에이전트 정리 권장 (watchdog 패닉 예방)\" with title \"⚠️ 메모리 경고\" sound name \"Basso\"" 2>/dev/null
else
  echo "$TS ok free=${FREE_PCT}% comp=${COMP_GB}G wired=${WIRED_GB}G py312=${PYCNT} py311=${PYCNT311}" >> "$LOG"
fi

# 로그 회전 (2000줄 초과 시 최근 1000줄만 유지)
if [ -f "$LOG" ] && [ "$(/usr/bin/wc -l < "$LOG")" -gt 2000 ]; then
  /usr/bin/tail -1000 "$LOG" > "$LOG.tmp" && /bin/mv "$LOG.tmp" "$LOG"
fi
