#!/bin/bash
# 정기 시크릿 스캔 (AKM H3·X4 개선, 2026-07-19)
# ~/.claude 자산과 ~/PKM에서 실키 패턴 탐지. /weekly-review에서 호출. 발견 시 exit 1.
# 제외: 알려진 로컬 전용 시크릿 보관처(git 제외 패턴과 동일) — 존재 자체는 인벤토리로 관리.

PATTERN='nfp_[A-Za-z0-9]{20,}|lsv2_pt_[a-f0-9_]{20,}|r8_[A-Za-z0-9]{20,}|sk-proj-[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_\-]{30,}|ghp_[A-Za-z0-9]{30,}|glpat-[A-Za-z0-9\-]{15,}|xoxb-[0-9]{5,}'
FOUND=0

# --public <경로>: 공개 배포 전 PII·키 점검 모드 (이메일·전화·주민번호·실키)
if [ "$1" = "--public" ] && [ -n "$2" ]; then
  PII='[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|01[016789]-?[0-9]{3,4}-?[0-9]{4}|[0-9]{6}-[1-4][0-9]{6}'
  HITS=$(grep -rnE "$PATTERN|$PII" "$2" 2>/dev/null | grep -vE "example|noreply|placeholder" | head -30)
  if [ -n "$HITS" ]; then
    echo "⚠️ 공개 배포물에서 PII/키 후보 발견 — 배포 전 제거 필요:"; echo "$HITS" | cut -c1-100 | sed 's/^/  /'
    exit 1
  fi
  echo "공개 배포 점검 OK — PII/키 후보 0건 ($2)"
  exit 0
fi


# 1) git 추적 대상(~/.claude 화이트리스트 자산) — 커밋되면 원격 유출로 이어지는 영역
HITS=$(cd "$HOME/.claude" && git grep -lE "$PATTERN" -- . 2>/dev/null | grep -v "scripts/secret-scan.sh")
if [ -n "$HITS" ]; then
  echo "⚠️ git 추적 자산에서 실키 패턴 발견:"; echo "$HITS" | sed 's/^/  /'
  FOUND=1
fi

# 2) ~/PKM (지식 노트에 키를 붙여넣는 실수 탐지)
HITS=$(grep -rlE "$PATTERN" "$HOME/PKM" --include="*.md" --include="*.txt" 2>/dev/null)
if [ -n "$HITS" ]; then
  echo "⚠️ PKM 문서에서 실키 패턴 발견:"; echo "$HITS" | sed 's/^/  /'
  FOUND=1
fi

# 3) settings.json env에 25자 이상 값 (키체인으로 옮겨야 할 후보)
LONGVALS=$(python3 -c "
import json
s=json.load(open('$HOME/.claude/settings.json'))
for k,v in s.get('env',{}).items():
    if len(v)>=25: print(f'  {k} ({len(v)}자)')" 2>/dev/null)
if [ -n "$LONGVALS" ]; then
  echo "⚠️ settings.json env에 장문 값(키체인 이전 후보):"; echo "$LONGVALS"
  FOUND=1
fi


# 4) ~/.zshrc 평문 키 (키체인 로더로 이전해야 할 후보)
HITS=$(grep -nE "$PATTERN|AQ\.[A-Za-z0-9_\-]{30,}" "$HOME/.zshrc" 2>/dev/null | grep -v "security find-generic-password")
if [ -n "$HITS" ]; then
  echo "⚠️ ~/.zshrc에 평문 키:"; echo "$HITS" | cut -c1-60 | sed 's/^/  /'
  FOUND=1
fi

JLINE="OK — 깨끗함"; [ "$FOUND" -ne 0 ] && JLINE="발견 있음"
echo "- $(date '+%Y-%m-%d %H:%M') secret-scan: $JLINE" >> "$HOME/.claude/audit-journal.md"
if [ "$FOUND" -eq 0 ]; then
  echo "시크릿 스캔 OK — 추적 자산·PKM·env 깨끗함"
  exit 0
fi
echo ""
echo "조치: 키체인 이전(security add-generic-password) 후 파일은 키체인 참조로 교체"
exit 1
