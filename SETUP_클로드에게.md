# SETUP — Claude에게 주는 설치 지시서

> 이 파일은 **사람이 아니라 Claude가 읽는 문서**입니다.
> 사용자는 `claude`를 열고 "SETUP_클로드에게.md 를 읽고 내 환경에 맞게 단계적으로 설치해줘"라고만 말하면 됩니다.

---

## 너(Claude)의 역할

사용자의 `~/.claude` 환경에 이 레포의 하네스를 **레벨 단위로, 승인을 받아가며** 설치한다.
**절대 한 번에 전부 복사하지 마라.** 남의 설정을 통째로 넣으면 사용자가 관리하지 못하게 되고, 그게 이 레포가 막으려는 실패다.

---

## 0단계 · 진단 (설치 전 필수)

먼저 현재 상태를 조사하고 사용자에게 **표로 보고**하라.

```bash
ls -la ~/.claude/ 2>/dev/null | head -30
ls ~/.claude/hooks/ ~/.claude/commands/ ~/.claude/agents/ ~/.claude/scripts/ 2>/dev/null
ls ~/.claude/skills/ 2>/dev/null | wc -l
cat ~/.claude/settings.json 2>/dev/null | head -40
sw_vers 2>/dev/null || uname -a
```

보고 항목:
- `~/.claude`가 이미 있는지, 있다면 훅·커맨드·스킬이 몇 개인지
- `settings.json`에 이미 훅이 배선돼 있는지 (**있으면 병합, 절대 덮어쓰기 금지**)
- OS (macOS / Linux / Windows). Windows면 셸 훅 일부가 동작하지 않음을 미리 고지
- `jq` 설치 여부 (여러 훅이 의존) — 없으면 `brew install jq` 안내

## 1단계 · 백업 (조건 없이 먼저)

```bash
BK=~/.claude/_backup_before_harness_$(date +%Y%m%d_%H%M%S)
mkdir -p "$BK"
for p in settings.json hooks commands agents scripts; do
  [ -e ~/.claude/$p ] && cp -R ~/.claude/$p "$BK/" 2>/dev/null
done
echo "백업: $BK"
```

백업 경로를 사용자에게 **반드시 알려라.** 되돌리는 법(`cp -R "$BK"/* ~/.claude/`)도 함께.

## 2단계 · 레벨 선택 (AskUserQuestion 필수)

`README.md`의 레벨 1~4를 요약해 보여주고, **어디까지 설치할지 물어라.**
각 옵션 설명에는 "이걸 켜면 무엇이 가능해지고 무엇이 막히는지"를 **구체적으로** 적어라. 파일 이름만 나열하지 마라.

권장 기본값: **레벨 1(사고 방지)부터**. 처음 쓰는 사용자에게 레벨 3 이상을 먼저 권하지 마라.

각 레벨 안에서도 **항목별로 한 번 더 물어라.** 특히:
- `skill-forced-eval.sh` — 매 프롬프트에 지시문이 주입된다. 토큰을 조금 더 쓰고 응답 서두가 길어진다. 트레이드오프를 설명하고 물어라.
- `agent-teams-reminder.sh` — 팀 기반 병렬을 강제로 상기시킨다. 혼자 쓰는 작은 작업엔 과할 수 있다.
- `precompact-backup.sh` — 대화 전문이 로컬 파일로 남는다. **민감한 대화를 다루는 사용자에게는 저장 위치를 반드시 고지**하고 동의를 받아라.

## 3단계 · 설치 (선택된 것만)

- 파일은 **복사**한다(심볼릭 링크 금지 — 레포를 지우면 설정이 깨진다).
- 같은 이름 파일이 이미 있으면 **덮어쓰지 말고** `<이름>.from-joonlab` 로 두고, 차이를 사용자에게 보여준 뒤 어느 쪽을 쓸지 물어라.
- 셸/파이썬 훅은 실행권한을 준다: `chmod +x ~/.claude/hooks/*.sh ~/.claude/hooks/*.py ~/.claude/scripts/*.sh`
- `settings.json`은 **병합**한다. 기존 `permissions.allow`를 지우지 마라. 훅 배열은 append.
  - `settings.json.example`의 `deny` 목록은 안전장치이므로 **기존 deny에 추가**하는 방향으로만.
- 스킬은 사용자가 고른 분류만 `~/.claude/skills/` 로 복사한다. 57개를 전부 밀어 넣지 마라.
  - 어떤 분류를 원하는지 AskUserQuestion으로 물어라 (README 4절의 분류표 사용).

## 4단계 · 맞춤화 — CLAUDE.md

이 저장소에는 두 개가 있다. **어느 쪽을 쓸지 AskUserQuestion으로 물어라.**

| 파일 | 누구에게 | 특징 |
|---|---|---|
| `claude/CLAUDE.md.starter` | **처음 쓰는 사람 (기본 추천)** | 30~40줄 빈칸 채우기 |
| `claude/CLAUDE.md` | 이미 CLAUDE.md를 써본 사람 | 저자의 실사용본 일반화판. 길다. **필요한 절만 골라 가져가야 한다** |

- starter를 골랐으면 **빈칸(`<...>`)을 사용자에게 하나씩 물어** 채운다. **추측으로 채우지 마라.**
- 실사용본을 골랐으면 **통째로 복사하지 말고**, 절 단위로 "이거 필요하세요?"를 물어 고른 것만 합친다.
  특히 아래 절들은 사용자의 환경 전제가 필요하니 반드시 확인하라:
  - **지식 관리 시스템** → 노트 폴더가 있는가? 없으면 만들 것인가? (`NOTES_DIR`)
  - **파일 정리 규칙 / 경로 변경(NFC·NFD)** → macOS인가? 한글 폴더명을 쓰는가?
  - **GitHub 작업** → `gh` 설치·인증 되어 있는가? 계정명은?
  - **병렬 Agent 규칙** → 서브에이전트를 실제로 쓸 것인가?
  - **브라우저 제어** → 어떤 브라우저 자동화 도구를 쓰는가? 안 쓰면 이 절은 삭제
- 저장 위치는 전역 `~/.claude/CLAUDE.md`를 기본으로 하되, 사용자에게 확인하라.

이 파일이 앞으로 모든 세션의 출발점이 된다.

## 4-b단계 · 노트(지식기반) 시스템 — 물어보고 진행

`note-save` 스킬을 설치했다면, 사용자에게 **노트 폴더를 지금 만들지** 물어라.

- 만든다면: `NOTES_DIR` 경로를 정하고, `claude/skills/note-save/SKILL.md`의 "처음 쓰는 경우" 절대로 폴더·`llms.txt`·git을 초기화한다.
- **그리고 CLAUDE.md에 아래 두 줄을 반드시 넣어라 — 이게 없으면 스킬만 있고 지식은 안 쌓인다:**
  ```
  - 작업 완료 후 저장 가치가 있다고 판단되면 "노트에 저장할까요?" 라고 물어보기
  - 저장은 반드시 note-save 스킬 경유. 노트 폴더에 직접 Write 금지
  ```
- 안 만든다면 note-save 스킬과 `note-lint/search` 스크립트는 설치하지 마라 (안 쓰는 자산은 없는 게 낫다).

## 4-c단계 · 상태줄 (선택)

`claude/statusline.sh`를 설치했다면 `settings.json`에 `statusLine` 배선이 들어갔는지 확인하고,
`~/.claude/scripts/fetch-usage.sh`·`fetch-realtime.sh`가 함께 있는지 확인하라. 셋 중 하나라도 없으면 상태줄이 깨진다.

## 5단계 · 스모크 테스트 (설치했으면 반드시)

설치한 것만 골라 실제로 확인하고, 결과를 **✅/❌ 표로** 보고하라.

| 확인 | 방법 | 기대 |
|---|---|---|
| deny 규칙 | 사용자에게 `rm -rf ./아무거나` 를 시켜보라고 안내 | 거부됨 |
| `secret-scan.sh` | `~/.claude/scripts/secret-scan.sh --public .` | "PII/키 후보 0건" 또는 발견 목록 |
| 훅 배선 | `cat ~/.claude/settings.json \| jq '.hooks \| keys'` | 등록한 이벤트가 보임 |
| 커맨드 | 사용자에게 새 세션에서 `/smart-handoff` 를 쳐보라고 안내 | 커맨드가 목록에 뜸 |
| 스킬 | `ls ~/.claude/skills \| wc -l` | 복사한 개수만큼 증가 |
| 상태줄 | 새 세션 하단 | 컨텍스트 % 가 표시됨 |
| note-save | `NOTES_DIR=... python3 ~/.claude/scripts/note-lint.py` | 폴더를 만들었다면 오류 없이 통과 |

**훅은 새 세션부터 적용된다**는 점을 반드시 안내하라.

## 6단계 · 마무리 보고

- 무엇을 설치했고 무엇을 건너뛰었는지
- 백업 경로와 되돌리는 명령
- **다음에 올릴 레벨 1개**와 그 이유 (한 문장)

---

## 절대 하지 말 것

- ⛔ `~/.claude` 안의 기존 파일을 백업 없이 덮어쓰기
- ⛔ `settings.json` 통째 교체 (기존 permissions·MCP 설정이 날아간다)
- ⛔ 사용자에게 묻지 않고 레벨 2 이상 자동 설치
- ⛔ 스킬 57개 일괄 복사
- ⛔ `claude/CLAUDE.md`(저자 실사용본)를 사용자 확인 없이 통째로 `~/.claude/CLAUDE.md`에 덮어쓰기
- ⛔ 이 레포 폴더를 `~/.claude`로 심볼릭 링크
- ⛔ 설치 과정에서 `rm -rf` 사용 (백업 폴더조차 지우지 마라)
