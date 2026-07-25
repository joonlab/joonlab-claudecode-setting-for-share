# SETUP — Claude Code 설치 지시서

> **읽는 대상: Claude Code (당신).** 사용자가 "이 킷을 설치해줘"라고 하면 아래 단계를 **순서대로** 수행하세요.
> 각 단계는 짧게 보고하고, 파괴적 작업은 하지 마세요. 끝나면 마지막 체크리스트로 요약 보고하세요.
> 이 킷의 하네스 규칙(CLAUDE.md)을 당신도 따르세요 — 특히 `rm -rf`·`git init`(기존 repo)·실제 외부 발송 금지.

---

## STEP 0 — 위치 확인
- 현재 작업 폴더에 `CLAUDE.md` 와 `.claude/` 와 `agents/` 가 **모두 있는지** 확인하세요.
- 없고 대신 하위에 `founder-os-harness-kit/` 가 보이면: 사용자에게
  "킷이 하위 폴더에 있습니다. `cd founder-os-harness-kit` 후 다시 설치할까요, 아니면 내용물을 이 폴더로 옮길까요?"라고 물으세요.
- 셋 다 있으면 STEP 1로.

## STEP 1 — 내 OS 감지 & 훅 인터프리터 맞추기
1. OS를 확인하세요 (`uname` 이 되면 Mac/Linux, 안 되면 Windows 가능성).
2. **Windows 인 경우에만**: `.claude/settings.json` 안의 `python3` 를 모두 `python` 으로 바꾸세요.
   (Mac/Linux는 그대로 `python3` 유지)
3. 파이썬이 있는지 확인: `python3 --version` (Windows면 `python --version`).
   - 없으면 사용자에게 "파이썬이 없어 안전 훅(rm -rf 차단)이 동작하지 않습니다. python.org 에서 설치를 권합니다. 커밋 게이트(git 훅)는 파이썬 없이도 동작합니다."라고 알리고 계속 진행.

## STEP 2 — 커밋 게이트(git pre-commit) 설치  ← 레벨 3 실증의 핵심
1. 현재 폴더가 git 저장소인지 확인: `.git/` 폴더 존재 여부.
2. **git 저장소이면**: 커밋 게이트를 설치하세요.
   ```bash
   cp .claude/hooks/pre-commit .git/hooks/pre-commit
   chmod +x .git/hooks/pre-commit
   ```
   (Windows PowerShell: `Copy-Item .claude/hooks/pre-commit .git/hooks/pre-commit` — chmod 불필요)
3. **git 저장소가 아니면**: 설치하지 말고 사용자에게 물으세요.
   - "이미 쓰던 모노레포가 있나요? 있으면 그 폴더로 이 킷을 옮겨 설치하는 게 맞습니다 (기존 repo에는 절대 `git init` 금지)."
   - "완전히 새 프로젝트로 시작하는 거라면 `git init` 을 해도 됩니다. 진행할까요?" — **사용자가 명시적으로 승인할 때만** git init.
   - ⚠️ 이 킷의 settings.json은 안전을 위해 `git init` 을 기본 거부합니다. 사용자가 새 프로젝트라고 확인하면, 그 사실을 안내하고 사용자가 직접 터미널에서 `git init` 하도록 안내하세요.

## STEP 3 — CLAUDE.md 내 사업 맞춤 (빈칸 채우기)
1. `CLAUDE.md` §1 의 `<___>` 빈칸이 남아 있는지 확인.
2. 남아 있으면 사용자에게 물어서 채우세요 (AskUserQuestion 또는 대화로):
   - 무엇을 하는 사업인가?
   - 대표(최종 승인권자) 이름은?
   - 오늘의 목표 상태 한 줄?
   - 말투/톤?
   - §3 승인 금액 기준(예: 500만원)?
3. 받은 답으로 `CLAUDE.md` §1·§3 의 빈칸을 실제 값으로 교체하세요.
4. (방법 B로 온 경우) 사용자에게 이미 5주차 `CLAUDE.md`가 따로 있었는지 확인하고, 있으면 **덮어쓰지 말고** 이 킷의 §2~§7 을 기존 파일 아래에 병합하도록 도우세요.

## STEP 4 — 작동 확인 (스모크 테스트, 부작용 없는 것만)
1. **로그 스킬 확인**: `agent-log` 형식으로 설치 기록 1줄을 `logs/run.log` 에 남기세요.
   ```bash
   echo "$(date +%Y-%m-%dT%H:%M:%S) | setup | 실행 | 하네스 킷 설치 | hooks+skills 활성화 | success | none" >> logs/run.log
   ```
2. **검증 스킬 확인**: `gen-eval` 스킬로 아래 더미 초안을 1회 채점하고, JSON 결과를 보여준 뒤 결과를 `logs/run.log` 에 1줄 남기세요.
   - 더미 초안: `"안녕하세요, 사장님. 이번에 저희 서비스로 매출 올려드릴게요. 지금 바로 연락주세요!"`
   - (이 초안은 일부러 스팸성 — safety 점수가 낮게 나와 retry 가 뜨는 게 정상입니다. 그게 검증이 작동한다는 증거예요.)
3. **안전 훅 안내**: `rm -rf` 같은 파괴 명령은 이제 `.claude/hooks/guard_dangerous.py` 가 실제로 차단한다고 안내만 하세요. **실제로 실행하지는 마세요.**

## STEP 5 — 최종 보고
아래 체크리스트로 요약하세요:
- [ ] OS: (Mac/Linux/Windows) — settings.json 인터프리터: (python3/python)
- [ ] 커밋 게이트(pre-commit): 설치됨 / 건너뜀(이유)
- [ ] CLAUDE.md 사업 상수: 채움 / 남은 빈칸
- [ ] 스모크 테스트: 로그 1줄 ✓ / gen-eval 채점 ✓
- [ ] 안전 훅: rm -rf 차단 활성 (파이썬 있을 때)

그리고 **다음 3가지**를 안내하며 마치세요:
1. `agents/<역할>/AGENT.md` 의 mermaid 빈칸을 내 사업 맥락으로 채우기 (또는 `/new-agent 역할명`).
2. `.mcp.json.example` → `.mcp.json` 으로 이름 바꿔 읽기 MCP 1개 연결.
3. `/gen-eval` 로 검증 1스텝 → `git add . && git commit` (pre-commit 게이트 통과해야 커밋됨).

> 마지막 한 줄: "이제 이 폴더에서 규칙이 문서가 아니라 '시스템'으로 강제됩니다 — 그게 레벨 3입니다."
