#!/bin/bash
# 정기 시크릿 스캔
# ~/.claude 자산과 노트 폴더($NOTES_DIR, 기본 ~/notes)에서 실키 패턴 탐지.
# /weekly-review에서 호출. 발견 시 exit 1.
# 제외: 알려진 로컬 전용 시크릿 보관처(git 제외 패턴과 동일) — 존재 자체는 인벤토리로 관리.

PATTERN='nfp_[A-Za-z0-9]{20,}|lsv2_pt_[a-f0-9_]{20,}|r8_[A-Za-z0-9]{20,}|sk-proj-[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_\-]{30,}|ghp_[A-Za-z0-9]{30,}|glpat-[A-Za-z0-9\-]{15,}|xoxb-[0-9]{5,}'
FOUND=0

# --public <경로>: 공개 배포 전 PII·키 점검 모드 (이메일·전화·주민번호·실키)
#
# ⚠️ 스캔 대상은 "배포될 파일"이지 저장소 내부 메타데이터가 아니다.
#    .git/ 을 스캔하면 null 커밋(0000…)이 전화번호 패턴에 걸려 **항상** 빨간불이 뜬다.
#    게이트가 상시 실패하면 사람이 무시하게 되고, 그때부터 게이트는 없는 것과 같다.
#    그래서 VCS·의존성·캐시 디렉토리는 제외하고, 대신 아래에서 별도로 점검한다.
if [ "$1" = "--public" ] && [ -n "$2" ]; then
  PII='[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|01[016789]-?[0-9]{3,4}-?[0-9]{4}|[0-9]{6}-[1-4][0-9]{6}'
  EXCL="--exclude-dir=.git --exclude-dir=node_modules --exclude-dir=__pycache__ --exclude-dir=.venv --exclude-dir=venv --exclude-dir=dist --exclude-dir=build"
  # -I: 바이너리 건너뜀 (PNG·모델 파일에서 우연히 매칭되는 것 방지)
  HITS=$(grep -rnIE $EXCL "$PATTERN|$PII" "$2" 2>/dev/null | grep -vE "example|noreply|placeholder|<.*>" | head -30)
  if [ -n "$HITS" ]; then
    echo "⚠️ 공개 배포물에서 PII/키 후보 발견 — 배포 전 제거 필요:"; echo "$HITS" | cut -c1-120 | sed 's/^/  /'
    exit 1
  fi

  # 중첩 .git — 다른 저장소를 통째로 복사해 왔다면 그 안의 로그에 **커밋 작성자 이메일**이 남아 있다.
  # 파일을 지워도 히스토리에는 남으므로, 발견되면 이름만 알리고 중단시킨다(내용은 출력하지 않는다).
  NESTED=$(find "$2" -mindepth 2 -name ".git" -maxdepth 4 2>/dev/null)
  if [ -n "$NESTED" ]; then
    echo "⚠️ 중첩 .git 발견 — 남의 저장소 히스토리(작성자 이메일 포함)가 딸려 올 수 있습니다:"
    echo "$NESTED" | sed 's/^/  /'
    echo "  조치: 해당 폴더의 .git 을 지우거나, 배포물에서 폴더째 제외하세요."
    exit 1
  fi

  echo "공개 배포 점검 OK — PII/키 후보 0건 ($2)"
  echo "  (제외: .git · node_modules · __pycache__ · 가상환경 · 빌드 산출물 · 바이너리)"
  exit 0
fi


# 1) git 추적 대상(~/.claude 화이트리스트 자산) — 커밋되면 원격 유출로 이어지는 영역
HITS=$(cd "$HOME/.claude" && git grep -lE "$PATTERN" -- . 2>/dev/null | grep -v "scripts/secret-scan.sh")
if [ -n "$HITS" ]; then
  echo "⚠️ git 추적 자산에서 실키 패턴 발견:"; echo "$HITS" | sed 's/^/  /'
  FOUND=1
fi

# 2) 노트 폴더 (지식 노트에 키를 붙여넣는 실수 탐지)
NOTES="${NOTES_DIR:-$HOME/notes}"
if [ -d "$NOTES" ]; then
  HITS=$(grep -rlE "$PATTERN" "$NOTES" --include="*.md" --include="*.txt" 2>/dev/null)
  if [ -n "$HITS" ]; then
    echo "⚠️ 노트 문서에서 실키 패턴 발견:"; echo "$HITS" | sed 's/^/  /'
    FOUND=1
  fi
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
  echo "시크릿 스캔 OK — 추적 자산·노트·env 깨끗함"
  exit 0
fi
echo ""
echo "조치: 키체인 이전(security add-generic-password) 후 파일은 키체인 참조로 교체"
exit 1
