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
# danger-guard 와 shared-config-guard 는 '문서로 적힌 금지'를 '실제 차단'으로 바꾸는 층이다.
# settings.json 의 permissions.deny 만으로는 명령 문자열 변형(세미콜론·서브셸)을 다 못 막는다.
for f in precompact-backup.sh danger-guard.py shared-config-guard.py check-unpaired-surrogates.py; do
  copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
for f in secret-scan.sh fetch-usage.sh fetch-realtime.sh fetch-rate-limit.sh; do
  copy_file "$REPO/claude/scripts/$f" "$DEST/scripts/$f"; done
copy_file "$REPO/claude/statusline.sh" "$DEST/statusline.sh"
say "  ※ danger-guard 는 PreToolUse 에 배선해야 동작합니다 (settings.README.md 참고)."
say "     배선 없이 파일만 복사하면 아무 일도 일어나지 않습니다."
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
  for f in stop-notify.sh convert-transcript.py session-boundary-advisor.py compact-reinject.py; do
    copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
  for f in migrate-claude-project-paths.py rename-session.py extract-session.py claude-session-reaper.py session-reaper-notify.sh; do
    copy_file "$REPO/claude/scripts/$f" "$DEST/scripts/$f"; done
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
  for f in skill-router.py skill-forced-eval.sh agent-teams-reminder.sh validate-askuserquestion.sh quality-gate.py; do
    copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
  for f in agents.md pipeline.md; do copy_file "$REPO/claude/commands/$f" "$DEST/commands/$f"; done
  for f in "$REPO"/claude/agents/*.md; do copy_file "$f" "$DEST/agents/$(basename "$f")"; done
  say "  ※ 스킬 라우터는 둘 중 하나만 배선하세요 — 둘 다 켜면 지시문이 두 번 주입됩니다."
  say "     skill-router.py(권장, 후보를 훅이 골라줌) / skill-forced-eval.sh(구버전, 단순 지시문)"
  say "  ※ quality-gate.py 는 ruff·shellcheck 가 있을 때만 검사합니다. 없으면 조용히 통과합니다."
  say ""
fi

# ── 레벨 4 · 자가 개선 ───────────────────────────────────────────────
if [[ "$LEVEL" -ge 4 ]]; then
  say "▸ 레벨 4 — 자가 개선"
  for f in weekly-review-reminder.sh session-quality-gate.py; do
    copy_file "$REPO/claude/hooks/$f" "$DEST/hooks/$f"; done
  copy_file "$REPO/claude/commands/weekly-review.md" "$DEST/commands/weekly-review.md"
  for f in instruction-audit.py skill-usage-stats.py memory-guard.sh note-lint.py note-search.py \
           memory-lint.py hook-profile.py sync-adapters.py claude-config-autocommit.sh; do
    copy_file "$REPO/claude/scripts/$f" "$DEST/scripts/$f"; done
  say "  ※ session-quality-gate.py 는 기본이 '관찰 모드'입니다 — 아무것도 차단하지 않고 로그만 남깁니다."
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
      하네스제작|harness)           LIST="hook-creator subagent-creator slash-command-creator find-skills skillsmp-search" ;;
      지식|knowledge)               LIST="note-save claude-history-viewer graphify" ;;
      브라우저|browser)             LIST="browser-automation cmux-browser aside-browser playwright-cli web-to-markdown" ;;
      문서|docs)                    LIST="markdown-formatter obsidian-markdown obsidian-bases json-canvas notion-to-obsidian medium-ko-guide hwpx pdf-resizer pdf-slide-viewer" ;;
      미디어|media)                 LIST="gemini-video-analysis gemini-agentic-vision nano-banana-pro openai-gpt-image-2 elevenlabs-stt whisper-subtitle srt-ko-translator youtube-download deepseek-ocr" ;;
      개발|dev)                     LIST="git-manager git-worktree claude-github-actions viteplus netlify-deploy slidev-master codex-with-claudecode gemini-with-claudecode" ;;
      langchain)                    LIST="langchain-fundamentals langchain-dependencies langchain-middleware langchain-rag langgraph-fundamentals langgraph-human-in-the-loop langgraph-persistence langsmith-dataset langsmith-evaluator langsmith-trace" ;;
      전체|all)                     LIST="$(ls "$REPO/claude/skills")" ;;
      *) say "  ? 모르는 분류: $g (오케스트레이션/하네스제작/지식/브라우저/문서/미디어/개발/langchain/전체)"; continue ;;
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

  # ★ settings.json 정리 — 이걸 안 하면 설치 직후부터 매 프롬프트에 에러가 납니다.
  #   settings.json.example 은 '전부 켰을 때'의 참조 배선이라 레벨 3·4 훅까지 들어 있는데,
  #   레벨 1·2 만 설치하면 그 파일들이 없는 상태로 배선만 남습니다.
  #   Claude Code 는 매 이벤트마다 없는 파일을 실행하려 하고, 사용자는 원인을 못 찾습니다.
  #   → 실제로 존재하는 훅만 남기고, 주석용 키(_README/_level)도 걷어냅니다.
  python3 - "$DEST" <<'PYEOF' || say "  ! settings.json 정리를 건너뛰었습니다 (수동 확인 필요)"
import json, os, sys

dest = sys.argv[1]
path = os.path.join(dest, "settings.json")
if not os.path.exists(path):
    sys.exit(0)

with open(path, encoding="utf-8") as f:
    cfg = json.load(f)

cfg.pop("_README", None)

def resolve(h):
    """이 훅이 가리키는 파일 경로. 없으면 None(=경로 없는 인라인 명령)."""
    target = (h.get("args") or [h.get("command", "")])[0]
    if "~/.claude/" not in target:
        return None
    return target.replace("~/.claude/", dest.rstrip("/") + "/")

removed = []
for event, groups in list(cfg.get("hooks", {}).items()):
    for group in groups:
        kept = []
        for h in group.get("hooks", []):
            h.pop("_level", None)
            p = resolve(h)
            if p is not None and not os.path.exists(p):
                removed.append(f"{event}: {os.path.basename(p)}")
                continue
            kept.append(h)
        group["hooks"] = kept
    cfg["hooks"][event] = [g for g in groups if g.get("hooks")]
cfg["hooks"] = {k: v for k, v in cfg["hooks"].items() if v}

with open(path, "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)
    f.write("\n")

if removed:
    print("  · 아직 설치 안 한 훅의 배선을 제거했습니다 (레벨을 올리면 다시 넣으세요):")
    for r in removed:
        print(f"      - {r}")
PYEOF
fi

say "완료."
say ""
say "다음:"
say "  1) settings.json 에 훅 배선이 들어갔는지 확인 → claude/settings.README.md"
say "  2) 새 세션을 여세요. 훅은 새 세션부터 적용됩니다."
say "  3) 스모크 테스트: ~/.claude/scripts/secret-scan.sh --public ."
command -v jq >/dev/null 2>&1 || say "  ⚠ jq 가 없습니다. 여러 훅이 jq 에 의존합니다 → brew install jq"
