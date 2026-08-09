#!/bin/bash
# 방치된 claude 세션이 쌓였는지 하루 한 번 확인해 알림만 보낸다.
# 자동 종료는 하지 않는다 — 종료는 사람이 목록을 보고 승인해야 한다.
#   claude-session-reaper.py --hours 24 --reap        (목록 확인)
#   claude-session-reaper.py --hours 24 --reap --yes  (실제 종료)

REAPER="$HOME/.claude/scripts/claude-session-reaper.py"
LOG="$HOME/.claude/logs/session-reaper.log"
THRESHOLD_GB=3          # 회수 가능량이 이만큼 넘을 때만 알림
export PATH="/opt/homebrew/bin:/usr/bin:/bin:$PATH"

[ -x "$REAPER" ] || exit 0

REPORT=$(/usr/bin/python3 "$REAPER" --hours 24 --json 2>/dev/null) || exit 0

read -r COUNT GB <<<"$(printf '%s' "$REPORT" | /usr/bin/python3 -c '
import json,sys
try: rows=json.load(sys.stdin)
except Exception: print("0 0"); sys.exit()
t=[r for r in rows if r["verdict"]=="reap"]
print(len(t), round(sum(r["rss_mb"] for r in t)/1024,1))
')"

[ -z "$COUNT" ] && exit 0
[ "$COUNT" -eq 0 ] && exit 0

# 회수량이 미미하면 조용히 넘어간다 (알림은 사람이 행동할 때만)
if [ "$(printf '%.0f' "$GB")" -lt "$THRESHOLD_GB" ]; then
  echo "$(date -Iseconds) quiet count=$COUNT gb=$GB" >> "$LOG"
  exit 0
fi

echo "$(date -Iseconds) notify count=$COUNT gb=$GB" >> "$LOG"
/usr/bin/osascript -e "display notification \"${COUNT}개 · ${GB}GB 회수 가능. 터미널에서 claude-session-reaper.py --hours 24 --reap 로 목록 확인\" with title \"🧹 방치된 claude 세션\" sound name \"Submarine\"" 2>/dev/null
