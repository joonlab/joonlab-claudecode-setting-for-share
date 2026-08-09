#!/bin/bash
# ~/.claude 를 하루 2회 자동 커밋한다.
#
# 왜: settings.json·CLAUDE.md·hooks·skills 는 모든 세션이 공유한다. 세션이 10개 넘게 동시에
# 도는 환경에서 한 세션이 다른 세션의 변경을 덮어써도 에러가 나지 않는다(silent lost update).
# git 이 유일한 되돌리기 수단인데 수동 커밋은 간격이 최대 8일까지 벌어졌다(2026-07-29 실측).
# 자동 커밋은 그 구간을 반나절로 줄인다.
#
# 안전장치
#  - 시크릿 스캔 실패 → 커밋하지 않는다 (무인 실행이 키를 밀어올리는 사고 방지)
#  - rebase/merge 진행 중이거나 index.lock 이 있으면 건너뛴다 (사람 작업 방해 금지)
#  - 변경이 없으면 아무것도 하지 않는다
#  - push 실패(오프라인)는 커밋만 남기고 넘어간다
#
# 수동 커밋은 그대로 하면 된다 — 이건 "빠뜨린 것을 줍는" 그물이지 대체물이 아니다.

set -uo pipefail
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
# launchd 는 로케일을 안 물려준다. C/POSIX 로 떨어지면 커밋 메시지의 한글이 깨진다
# (cmux_korean-path-cd-locale_260609 와 같은 계열의 함정).
export LANG="${LANG:-en_US.UTF-8}" LC_CTYPE="${LC_CTYPE:-en_US.UTF-8}"

REPO="$HOME/.claude"
LOG="$HOME/.claude/logs/config-autocommit.log"
mkdir -p "$(dirname "$LOG")"

log() { echo "$(date -Iseconds) $*" >> "$LOG"; }

cd "$REPO" 2>/dev/null || { log "skip: repo 없음"; exit 0; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { log "skip: git 아님"; exit 0; }

# 사람이 손대는 중이면 비켜준다
if [ -f .git/index.lock ] || [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ] || [ -f .git/MERGE_HEAD ]; then
  log "skip: git 작업 진행 중(lock/rebase/merge)"
  exit 0
fi

# 변경 없으면 조용히 종료
if [ -z "$(git status --porcelain)" ]; then
  exit 0
fi

CHANGED=$(git status --porcelain | wc -l | tr -d ' ')

# ---- 시크릿 게이트 (실패하면 커밋 금지) ----
SCAN="$HOME/.claude/scripts/secret-scan.sh"
if [ -x "$SCAN" ]; then
  if ! SCAN_OUT=$("$SCAN" 2>&1); then
    log "ABORT: 시크릿 스캔 실패 — 커밋하지 않음 ($CHANGED개 대기)"
    echo "$SCAN_OUT" | head -20 >> "$LOG"
    /usr/bin/osascript -e 'display notification "시크릿 스캔 실패로 자동 커밋을 중단했습니다. ~/.claude/logs/config-autocommit.log 확인" with title "⚠️ claude-config 자동 커밋 중단" sound name "Basso"' 2>/dev/null
    exit 1
  fi
else
  log "warn: secret-scan.sh 없음 — 스캔 없이 진행"
fi

# ---- 커밋 ----
SUMMARY=$(git status --porcelain | awk '{print $NF}' | sed 's|/.*||' | sort -u | head -6 | paste -sd' ' -)
git add -A
if git commit -q -m "chore(auto): ~/.claude 자동 스냅샷 — ${CHANGED}개 변경

$(git diff --cached --name-status | head -30)

세션 간 lost update 대비 자동 커밋(claude-config-autocommit.sh).
수동 커밋을 대체하지 않는다." 2>>"$LOG"; then
  HASH=$(git rev-parse --short HEAD)
  # ⚠️ 한글이 바로 뒤에 붙는 변수는 반드시 중괄호로 감싼다.
  # `$CHANGED개` 로 쓰면 bash 가 변수명을 "CHANGED개"로 읽어 set -u 에서 죽는다.
  log "commit $HASH (${CHANGED}개: $SUMMARY)"
else
  log "warn: 커밋할 것 없음 또는 커밋 실패"
  exit 0
fi

# ---- push (실패는 무시) ----
if git push -q origin main 2>>"$LOG"; then
  log "push OK"
else
  log "warn: push 실패(오프라인 등) — 다음 실행 때 함께 올라감"
fi

exit 0
