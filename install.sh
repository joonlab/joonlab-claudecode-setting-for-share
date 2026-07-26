#!/usr/bin/env bash
# joonlab-claudecode-setting-for-share — 레벨별 설치 스크립트
#
#   ./install.sh --level 1          레벨 1만 (사고 방지)
#   ./install.sh --level 2          레벨 1+2
#   ./install.sh --level 3 --skills 오케스트레이션,문서
#   ./install.sh --level 1 --dry-run
#
# 원칙: 덮어쓰지 않는다. 기존 파일은 백업하고, 충돌하면 .from-joonlab 로 옆에 둔다.
# 권장: 이 스크립트 대신 `claude` 를 열고 "SETUP_클로드에게.md 읽고 설치해줘" 라고 하세요.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${CLAUDE_HOME:-$HOME/.claude}"
LEVEL=1
DRY=0
SKILLS_ARG=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --level)   LEVEL="$2"; shift 2 ;;
    --skills)  SKILLS_ARG="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "알 수 없는 옵션: $1"; exit 1 ;;
  esac
done

say()  { printf '%s\n' "$*"; }
run()  { if [[ $DRY -eq 1 ]]; then say "  [dry-run] $*"; else eval "$@"; fi; }

# ── 안전 복사: 이미 있으면 덮지 않고 .from-joonlab 로 ────────────────
copy_file() {
  local src="$1" dst="$2"
  if [[ -e "$dst" ]]; then
    if cmp -s "$src" "$dst"; then say "  = 동일     $(basename "$dst")"; return; fi
    say "  ! 충돌     $(basename "$dst") → $(basename "$dst").from-joonlab (직접 비교 후 병합하세요)"
    run "cp '$src' '$dst.from-joonlab'"
  else
    say "  + 설치     $(basename "$dst")"
    run "cp '$src' '$dst'"
  fi
}

say "설치 대상: $DEST"
say "레벨: $LEVEL${DRY:+}$([[ $DRY -eq 1 ]] && echo '  (dry-run)')"
say ""

# ── 0. 백업 ──────────────────────────────────────────────────────────
if [[ -d "$DEST" ]]; then
  BK="$DEST/_backup_before_harness_$(date +%Y%m%d_%H%M%S)"
  say "▸ 백업 → $BK"
  run "mkdir -p '$BK'"
  for p in settings.json hooks commands agents scripts; do
    [[ -e "$DEST/$p" ]] && run "cp -R '$DEST/$p' '$BK/' 2>/dev/null || true"
  done
  say "  되돌리기: cp -R '$BK'/* '$DEST'/"
else
  run "mkdir -p '$DEST'"
fi
run "mkdir -p '$DEST/hooks' '$DEST/commands' '$DEST/agents' '$DEST/scripts' '$DEST/skills'"
say ""

# ── 레벨 1 · 사고 방지 ───────────────────────────────────────────────
say "▸ 레벨 1 — 사고 방지"
for f in precompact-backup.sh; do copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
for f in secret-scan.sh fetch-usage.sh fetch-realtime.sh; do copy_file "$REPO/claude/scripts/$f" "$DEST/scripts/$f"; done
copy_file "$REPO/claude/statusline.sh" "$DEST/statusline.sh"
if [[ ! -e "$DEST/settings.json" ]]; then
  copy_file "$REPO/claude/settings.json.example" "$DEST/settings.json"
else
  say "  ! settings.json 이미 있음 — 통째 교체하지 않습니다."
  say "    claude/settings.json.example 의 permissions.deny 와 hooks 를 직접 병합하세요."
  say "    해설: claude/settings.README.md"
fi
say ""

# ── 레벨 2 · 맥락 관리 ───────────────────────────────────────────────
if [[ "$LEVEL" -ge 2 ]]; then
  say "▸ 레벨 2 — 맥락 관리"
  for f in stop-notify.sh convert-transcript.py; do copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
  for f in migrate-claude-project-paths.py rename-session.py; do copy_file "$REPO/claude/scripts/$f" "$DEST/scripts/$f"; done
  for f in smart-handoff.md smart-handoff-parallel.md; do copy_file "$REPO/claude/commands/$f" "$DEST/commands/$f"; done
  copy_file "$REPO/claude/prompts.md" "$DEST/prompts.md"
  if [[ -d "$DEST/skills/claude-history-viewer" ]]; then say "  = 이미 있음 claude-history-viewer"
  else say "  + 스킬 claude-history-viewer (과거 세션 검색·재개)"; run "cp -R '$REPO/claude/skills/claude-history-viewer' '$DEST/skills/'"; fi
  say "  ※ 뷰어를 실제로 띄우려면: pip install fastapi uvicorn pydantic → SKILL.md 의 Setup 참고"
  mkdir -p "$DEST/memory" 2>/dev/null || true
  copy_file "$REPO/claude/memory/README.md" "$DEST/memory/README.md"
  if [[ ! -e "$DEST/CLAUDE.md" ]]; then
    copy_file "$REPO/claude/CLAUDE.md.starter" "$DEST/CLAUDE.md"
    say "    → 빈칸(<...>)을 채우세요. Claude에게 시켜도 됩니다."
    say "    → 제 실사용본 전체가 필요하면 claude/CLAUDE.md 를 보고 필요한 절만 옮기세요."
  else
    say "  = CLAUDE.md 이미 있음 — 건드리지 않습니다."
  fi
  say ""
fi

# ── 레벨 3 · 강제와 병렬 ─────────────────────────────────────────────
if [[ "$LEVEL" -ge 3 ]]; then
  say "▸ 레벨 3 — 강제와 병렬"
  for f in skill-forced-eval.sh agent-teams-reminder.sh validate-askuserquestion.sh check-unpaired-surrogates.py; do
    copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
  for f in agents.md pipeline.md; do copy_file "$REPO/claude/commands/$f" "$DEST/commands/$f"; done
  for f in "$REPO"/claude/agents/*.md; do copy_file "$f" "$DEST/agents/$(basename "$f")"; done
  say "  ※ skill-forced-eval.sh 는 매 프롬프트에 지시문을 주입합니다(토큰 약간 증가)."
  say ""
fi

# ── 레벨 4 · 자가 개선 ───────────────────────────────────────────────
if [[ "$LEVEL" -ge 4 ]]; then
  say "▸ 레벨 4 — 자가 개선"
  copy_file "$REPO/claude/hooks/weekly-review-reminder.sh" "$DEST/hooks/weekly-review-reminder.sh"
  copy_file "$REPO/claude/commands/weekly-review.md" "$DEST/commands/weekly-review.md"
  for f in instruction-audit.py skill-usage-stats.py memory-guard.sh note-lint.py note-search.py; do
    copy_file "$REPO/claude/scripts/$f" "$DEST/scripts/$f"; done
  if [[ -d "$DEST/skills/note-save" ]]; then say "  = 이미 있음 note-save"
  else say "  + 스킬 note-save"; run "cp -R '$REPO/claude/skills/note-save' '$DEST/skills/'"; fi
  say "  ※ note-save 를 쓰려면 NOTES_DIR 환경변수를 지정하세요 (기본 ~/notes)."
  say ""
fi

# ── 스킬 (명시 요청 시에만) ──────────────────────────────────────────
if [[ -n "$SKILLS_ARG" ]]; then
  say "▸ 스킬 설치: $SKILLS_ARG"
  IFS=',' read -ra GROUPS <<< "$SKILLS_ARG"
  for g in "${GROUPS[@]}"; do
    case "$g" in
      오케스트레이션|orchestration) LIST="agent-council framework-selection deep-agents-core deep-agents-memory deep-agents-orchestration goal-prompt-builder" ;;
      하네스제작|harness)           LIST="hook-creator subagent-creator slash-command-creator" ;;
      브라우저|browser)             LIST="browser-automation cmux-browser aside-browser playwright-cli web-to-markdown" ;;
      문서|docs)                    LIST="markdown-formatter obsidian-markdown obsidian-bases json-canvas notion-to-obsidian medium-ko-guide hwpx pdf-resizer pdf-slide-viewer" ;;
      미디어|media)                 LIST="gemini-video-analysis gemini-agentic-vision nano-banana-pro openai-gpt-image-2 elevenlabs-stt whisper-subtitle srt-ko-translator youtube-download deepseek-ocr" ;;
      개발|dev)                     LIST="git-manager git-worktree claude-github-actions viteplus netlify-deploy slidev-master codex-with-claudecode gemini-with-claudecode" ;;
      langchain)                    LIST="langchain-fundamentals langchain-dependencies langchain-middleware langchain-rag langgraph-fundamentals langgraph-human-in-the-loop langgraph-persistence langsmith-dataset langsmith-evaluator langsmith-trace" ;;
      전체|all)                     LIST="$(ls "$REPO/claude/skills")" ;;
      *) say "  ? 모르는 분류: $g (오케스트레이션/하네스제작/브라우저/문서/미디어/개발/langchain/전체)"; continue ;;
    esac
    for s in $LIST; do
      if [[ -d "$DEST/skills/$s" ]]; then say "  = 이미 있음 $s"
      else say "  + 스킬 $s"; run "cp -R '$REPO/claude/skills/$s' '$DEST/skills/'"; fi
    done
  done
  say ""
fi

# ── 마무리 ───────────────────────────────────────────────────────────
if [[ $DRY -eq 0 ]]; then
  chmod +x "$DEST"/hooks/*.sh "$DEST"/hooks/*.py "$DEST"/scripts/*.sh "$DEST"/statusline.sh 2>/dev/null || true
fi

say "완료."
say ""
say "다음:"
say "  1) settings.json 에 훅 배선이 들어갔는지 확인 → claude/settings.README.md"
say "  2) 새 세션을 여세요. 훅은 새 세션부터 적용됩니다."
say "  3) 스모크 테스트: ~/.claude/scripts/secret-scan.sh --public ."
command -v jq >/dev/null 2>&1 || say "  ⚠ jq 가 없습니다. 여러 훅이 jq 에 의존합니다 → brew install jq"
