# joonlab-claudecode-setting-for-share

> **1년 넘게 매일 쓰면서 쌓인 Claude Code 하네스 설정 한 벌.**
> 개인적인 것 · 민감한 것 · 특정 프로젝트에만 쓰는 것만 빼고 대부분 그대로 공개합니다.

Claude Code를 "질문하면 답해주는 챗봇"으로 쓰다가, **"내 규칙 안에서 알아서 일하는 시스템"** 으로 넘어가려는 분들을 위한 설정 모음입니다.

---

## ⚡ 3분 안에 — 이것만 하시면 됩니다

**파일을 손으로 옮기지 마세요.** 이 저장소에는 *사람이 아니라 Claude가 읽는 설치 지시서*(`SETUP_클로드에게.md`)가 들어 있습니다. 진단·백업·레벨 선택·충돌 처리·스모크 테스트가 전부 그 안에 적혀 있어요.

**① 받기**

```bash
git clone https://github.com/joonlab/joonlab-claudecode-setting-for-share.git
cd joonlab-claudecode-setting-for-share
claude
```

**② Claude에게 이 문장 그대로 붙여넣기**

```
SETUP_클로드에게.md 를 읽고, 내 환경에 맞게 단계적으로 설치해줘.

전부 한 번에 넣지 말고 레벨을 구분해서, 각 단계마다 AskUserQuestion으로 나에게 물어보고 진행해.
기존 내 설정은 절대 덮어쓰지 말고, 충돌하면 어떻게 다른지 보여주고 나한테 물어봐.
설치 끝나면 실제로 작동하는지 스모크 테스트까지 하고, 되돌리는 방법도 알려줘.
```

**③ 그다음은 Claude가 알아서 합니다**

```
① 지금 내 ~/.claude 상태 진단 (뭐가 이미 있는지, OS는 뭔지, jq는 있는지)
② 통째로 백업 (되돌리는 명령까지 알려줌)
③ 레벨 1~4 중 어디까지 넣을지 물어봄 → 각 항목도 한 번 더 물어봄
④ 선택한 것만 설치 (같은 이름 파일은 덮어쓰지 않고 옆에 두고 비교)
⑤ 실제로 작동하는지 스모크 테스트
⑥ "다음에 올릴 레벨 1개" 추천
```

> **처음이라면 레벨 1(사고 방지)만 켜세요.** 10분이면 되고, 그것만으로도 "AI가 사고 치는" 부류는 거의 사라집니다.
> 설치가 끝나면 아래 **[§2 설치하고 나서 첫 5분](#2-설치하고-나서-첫-5분--여기서-대부분-멈춥니다)** 으로 가세요.

<details>
<summary>git 이 없거나 · zip 으로 받았거나 · 터미널이 어색하시면</summary>

**클론도 Claude에게 시키면 됩니다.** 아무 폴더에서 `claude` 를 연 뒤:

```
https://github.com/joonlab/joonlab-claudecode-setting-for-share

위 레포를 적당한 위치에 clone 받고, 그 안의 SETUP_클로드에게.md 를 읽고
내 환경에 맞게 단계적으로 설치해줘. 각 단계마다 AskUserQuestion으로 나한테 물어보고 진행해.
```

**zip으로 받으셨다면** 압축을 푼 **폴더 경로**(zip 파일 경로 말고)를 알려주는 게 제일 확실합니다:

```
/Users/내이름/Downloads/joonlab-claudecode-setting-for-share

위 폴더에 Claude Code 하네스 설정 모음이 들어있어.
그 안의 SETUP_클로드에게.md 를 읽고, 내 환경에 맞게 단계적으로 설치해줘.
전부 한 번에 넣지 말고 레벨을 구분해서, 각 단계마다 나에게 물어보고 진행해.
```

- **macOS 폴더 경로 복사**: Finder에서 폴더 우클릭 → `Option`(⌥) 꾹 → `경로 이름으로 복사`
- **Windows**: 폴더 우클릭 → `경로로 복사`

</details>

<details>
<summary>스크립트로 한 번에 넣고 싶다면 (권장하지 않음)</summary>

```bash
./install.sh --level 1 --dry-run    # 먼저 뭐가 복사될지 확인
./install.sh --level 1              # 실제 설치
```

`--dry-run`은 아무것도 바꾸지 않고 계획만 보여줍니다. **처음이라면 위의 Claude 방식을 강력히 권합니다** — 스크립트는 여러분 환경을 모릅니다.

</details>

---

## 0. 먼저 — 하네스가 뭔가요

```
에이전트 = 모델 + 하네스
```

모델(Claude)은 이미 똑똑합니다. 그런데 똑똑한 사람을 새로 뽑아놓고 **아무 안내도, 규칙도, 결재선도 없이** 일을 시키면 어떻게 될까요? 매번 다르게 일하고, 물어봐야 할 걸 혼자 판단하고, 사고를 쳐도 아무도 못 막습니다.

**하네스는 그 안내·규칙·결재선입니다.** 마구(馬具)라는 뜻 그대로, 힘을 없애는 게 아니라 **힘이 원하는 방향으로 나가게** 하는 장치예요.

이 저장소는 하네스를 6개 축으로 나눠 관리합니다.

| 축 | 뭘 정하는가 | 이 저장소에서 |
|---|---|---|
| ① **구조** | 에이전트를 몇 개, 어떻게 배치할지 | `claude/agents/` |
| ② **맥락** | AI가 뭘 알고 시작하는지 | **`claude/CLAUDE.md`**, `memory/`, 스킬 |
| ③ **계획** | "해줘" 대신 단계를 나누는 법 | `claude/prompts.md`, `goal-prompt-builder`, `docs/` |
| ④ **실행** | 어떤 도구(스킬)로 실제 일하는지 | `claude/skills/` 61개 |
| ⑤ **검증** | 만든 AI 말고 **다른 눈**으로 확인 | `agent-council`, 훅, `secret-scan.sh` |
| ⑥ **개선** | 로그를 쌓아 시스템이 스스로 나아짐 | `note-save`+`llms.txt`, `/weekly-review`, `instruction-audit.py`, `hook-profile.py` |

> **한 줄 원칙**: 만들어놓기만 하면 **레벨 2**, 시스템이 규칙을 **강제하면 레벨 3**, 시스템이 **스스로를 고치면 레벨 4**.
> 문서에 "하지 마"라고 적는 것과, 훅이 실제로 막는 것은 완전히 다른 단계입니다.

---

## 1. 상황별로 이렇게 말하시면 됩니다

**설치는 나중에, 일단 뭐가 있는지만 보고 싶을 때**
```
이 폴더의 README.md 와 docs/ 를 읽고, 내 상황에 뭐가 제일 도움될지 3개만 골라서
각각 "이걸 켜면 뭐가 달라지는지"를 내 언어로 설명해줘. 아직 설치는 하지 마.
```

**내 지금 상태부터 진단받고 싶을 때**
```
docs/02_레벨_사다리와_자가진단.md 를 읽고, 내 ~/.claude 와 지금 프로젝트를 실제로 조사해서
5개 축이 각각 몇 레벨인지 판정해줘.
단, 정직 규칙을 지켜 — 파일·설정·로그로 증거를 못 대는 축은 한 칸 내려 적어.
마지막에 "가장 약한 축 1개 + 이번 주에 할 다음 한 칸"만 알려줘.
```

**이미 내 CLAUDE.md가 있어서 겹칠까 걱정될 때**
```
이 폴더의 claude/CLAUDE.md 와 내 기존 ~/.claude/CLAUDE.md 를 나란히 비교해줘.
① 내게 없는데 가져오면 좋을 것 ② 이미 있어서 건너뛸 것 ③ 서로 충돌하는 것
이렇게 세 갈래로 나눠서 표로 보여주고, 바로 고치지는 마. 내가 고르면 그때 합쳐줘.
```

**필요한 것만 골라 담고 싶을 때**
```
나는 <내가 하는 일 — 예: 1인 마케팅 대행, 개발 안 함>이야.
이 폴더의 claude/skills 목록을 보고 나한테 실제로 쓸모 있을 것만 5개 이하로 추리고,
나머지는 왜 뺐는지 한 줄로 알려줘. 고른 것만 설치해줘.
```

**설치한 뒤 한 단계 더 올릴 때**
```
지금 내 ~/.claude 에 이 저장소에서 뭘 설치했는지 확인하고, 다음 레벨로 올려줘.
새로 켜지는 것마다 뭐가 달라지는지 먼저 설명하고 나한테 물어봐.
```

**되돌리고 싶을 때**
```
아까 설치할 때 만든 _backup_before_harness_* 폴더를 찾아서,
지금 상태와 뭐가 다른지 보여주고 원래대로 되돌려줘.
```

> [!tip] 프롬프트에 공통으로 들어간 것
> **"단계적으로 / 각 단계마다 물어보고 / 덮어쓰지 말고 / 설치 후 테스트"** — 이 네 가지입니다.
> 남의 설정을 받을 때 이 네 마디만 붙이면 사고가 거의 안 납니다. **이 저장소가 아닌 다른 오픈소스 하네스를 받을 때도 똑같이 쓰세요.**
> (그 확장판이 [`claude/prompts.md`](claude/prompts.md)의 "남의 하네스를 내 설정에 도입할 때"입니다.)

---

## 2. 설치하고 나서 첫 5분 — 여기서 대부분 멈춥니다

설정을 깔아놓고 **아무것도 안 달라졌다고 느끼는 게 가장 흔한 실패**입니다. 이유는 셋 중 하나예요.
아래 순서대로 5분만 확인하세요.

### ① 새 세션을 여셨나요 (30초)

**훅은 이미 열려 있는 세션에 적용되지 않습니다.** 설치한 창을 닫고 새로 `claude`를 여세요.
이걸 안 해서 "안 되는데요"가 되는 경우가 제일 많습니다.

### ② 진짜로 막히는지 봅니다 (1분)

레벨 1을 켰다면, Claude에게 이렇게 시켜보세요:

```
아무 임시 폴더에서 rm -rf 로 뭔가 지우려고 시도해봐. (실제로 지우지는 말고)
```

거부되면 성공입니다. **차단이 눈에 보이는 순간이 하네스를 체감하는 첫 지점입니다.**
아무 일도 안 일어나면 배선이 안 된 겁니다 → `claude/settings.README.md` 를 보고 `settings.json` 의 `hooks` 를 확인하세요.

> 파일을 복사하는 것과 배선하는 것은 다릅니다. **훅 파일이 있어도 `settings.json`에 등록되지 않으면 아무 일도 일어나지 않습니다.**

### ③ 상태줄에 숫자가 보이나요 (30초)

새 세션 아래쪽에 컨텍스트 잔량 %가 뜨면 정상입니다.
안 보이면 `statusline.sh` + `scripts/fetch-usage.sh` + `fetch-realtime.sh` 셋이 다 있는지 확인하세요 — 하나만 없어도 상태줄이 깨집니다.

### ④ 그리고 **하나를 내 것으로 고칩니다** (3분) ★

여기가 진짜 시작입니다. 받은 그대로 쓰면 남의 설정이고, 한 줄이라도 고치면 내 것이 됩니다.

가장 값싸고 효과가 큰 것부터:

```
~/.claude/CLAUDE.md 를 열고, 아래 세 가지를 내 상황에 맞게 고쳐줘.
① 내가 하는 일이 뭔지 (한 줄)
② 나한테 반드시 물어봐야 하는 결정 3개
③ 보고할 때 지켜야 할 형식

내가 답하면 그때 파일에 반영해. 지금 추측으로 채우지 마.
```

**②가 핵심입니다.** "무엇을 자동으로 해도 되고 무엇은 내 사인이 필요한가" —
이게 정해지면 그때부터 AI에게 일을 맡길 수 있습니다. 안 정해져 있으면 매번 불안해서 다 확인하게 되고, 그러면 자동화가 아닙니다.

### ⑤ 안 쓸 건 끕니다

**안 쓰는 설정은 있는 것보다 없는 게 낫습니다.** 스킬이 많으면 AI가 뭘 쓸지 헷갈리고, 훅이 많으면 매 프롬프트가 무거워집니다.

```
내 ~/.claude/skills 에 있는 것 중에 지난 2주간 한 번도 안 쓴 게 뭔지 보고,
정말 안 쓸 것 같은 건 지우자고 제안해줘. (지우기 전에 나한테 물어봐)
```

(`scripts/skill-usage-stats.py` 가 실제 사용 통계를 뽑아줍니다.)

---

## 3. 레벨별 도입 순서 (★ 이게 이 저장소의 핵심)

**한 번에 다 넣지 마세요.** 저도 1년에 걸쳐 하나씩 쌓았습니다. 아래 순서대로 가면 각 단계에서 "무엇이 좋아졌는지"가 체감됩니다.

### 🟢 레벨 1 — 사고 방지 (오늘 당장, 10분)

> "AI가 사고 치는 걸 먼저 막는다. 생산성은 그 다음."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| `settings.json.example`의 `permissions.deny` | `rm -rf`·`sudo rm`·`git reset --hard` 등이 **거부**됨 (승인 팝업도 안 뜸) |
| ★ **`hooks/danger-guard.py`** | deny 목록이 못 잡는 **변형된 명령**까지 3단(거부/되물음/통과)으로 게이팅. `~/.claude` 삭제·전역 데몬 kill·SSH키 덮어쓰기는 **거부**, `git reset --hard`·넓은 `pkill`·크리덴셜 읽기는 **되물음**, 빌드 산출물 정리는 그냥 통과. **승인 팝업을 꺼놔도 유효**합니다 |
| ★ `hooks/shared-config-guard.py` | 창을 여러 개 띄워 쓸 때 **한쪽 변경이 조용히 사라지는 것**(lost update)을 차단. 에러 없이 없어지는 게 제일 무섭습니다 |
| `hooks/precompact-backup.sh` | 컨텍스트가 압축되기 직전 대화 전문이 **Markdown으로 자동 백업**. 날려먹고 후회하는 일이 사라짐 |
| `hooks/check-unpaired-surrogates.py` | 깨진 유니코드가 섞여 API가 400으로 죽는 것을 미리 정리 |
| `scripts/secret-scan.sh` | 공개 배포·커밋 전에 **API 키·이메일·전화번호**가 섞였는지 검사. `--public <폴더>`로 배포 직전 게이트 |
| `statusline.sh` | 컨텍스트 잔량이 늘 보이고 80%·90%에 경고. "언제 핸드오프할지"를 감이 아니라 숫자로 판단 |

### 🔵 레벨 2 — 맥락 관리 (첫 주)

> "AI가 매번 처음부터 시작하지 않게 한다."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| **`CLAUDE.md`** (실물) 또는 `CLAUDE.md.starter` | "여긴 뭐 하는 곳이고, 뭘 하면 안 되고, 어떻게 보고해라"가 매 세션 고정됨. **처음이면 starter부터** |
| ★ `hooks/session-boundary-advisor.py` | 컨텍스트 65%·80%에서 **"압축할까, 새 세션으로 갈까"** 를 판단할 신호를 줍니다(구간당 1회). 판단 기준은 `CLAUDE.md`의 "세션 경계 판단" 절 |
| ★ `hooks/compact-reinject.py` | 압축 **직후 한 번**, "무엇이 날아갔는지"를 확인시킵니다. 규칙은 압축을 견디지만 **"아까 그건 아니라고 했잖아"는 안 견딥니다** |
| `memory/README.md` | 자동 메모리를 스키마로 관리 — 규칙은 CLAUDE.md, 사실은 메모리, 지식은 노트 |
| `prompts.md` | 되묻기·병렬·프로젝트 시작 등 **설정 안 바꾸고 오늘부터** 쓰는 것들 |
| `commands/smart-handoff.md` | 긴 세션을 **작업 블록 단위로 압축**해 넘김 |
| `commands/smart-handoff-parallel.md` | 위의 병렬판 — 블록별로 동시에 압축하고, **merge verifier가 손실을 먼저 검출** |
| `skills/claude-history-viewer` | 과거 세션을 **검색해서 다시 찾을 수 있게** 됨 (키워드·의미·하이브리드) |
| `scripts/claude-session-reaper.py` | 켜놓고 잊은 세션을 찾아 정리 제안 (실측: 방치 세션 27개가 17GB를 잡고 있었음) |
| `hooks/stop-notify.sh` | 긴 작업이 끝나면 알림 |

### 🟡 레벨 3 — 강제와 병렬 (익숙해진 뒤)

> "지키는 것보다 어기는 게 어렵게 만든다."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| ★ `hooks/skill-router.py` | 프롬프트를 보고 **관련 있을 법한 스킬 후보를 훅이 결정론적으로 추려서** 넘깁니다. 판단만 모델이 합니다. 스킬을 만들어놓고 안 쓰는 문제가 사라짐 |
| `hooks/skill-forced-eval.sh` | 위의 **구버전**(단순 지시문 주입). 둘 중 **하나만** 켜세요 — 둘 다 켜면 중복 주입됩니다 |
| `hooks/validate-askuserquestion.sh` | AI가 되묻는 도구를 잘못 호출하면 **차단하고 올바른 형식을 알려줌** |
| `hooks/agent-teams-reminder.sh` | 병렬 작업 요청 시 절차를 상기시킴 |
| `hooks/quality-gate.py` | 편집 **직후** 문법 검사(ruff·shellcheck·biome). 깨진 파일이 한참 뒤에 발견되는 걸 막음. **도구가 없으면 조용히 통과** |
| `commands/agents.md`, `commands/pipeline.md` | 여러 에이전트를 굴리는 표준 절차 |
| `agents/*.md` | 특정 작업 전용 서브에이전트 6종 (번역·포맷·추출 등) |

### 🟣 레벨 4 — 자가 개선 (한 달 뒤)

> "시스템이 시스템을 고친다."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| **`skills/note-save`** + `scripts/note-lint.py`·`note-search.py` | 작업이 끝나면 AI가 **"노트에 저장할까요?"라고 먼저 물어봄.** 저장 시 인덱스 등재·검증·커밋까지 계약으로 강제 → 지식이 실제로 쌓임 |
| `commands/weekly-review.md` | 주 1회 지난 작업을 집계해 **"3번 반복한 건 스킬로, 3번 실수한 건 규칙으로"** 를 판단 |
| ★ `hooks/session-quality-gate.py` | 턴이 끝날 때 이번에 바꾼 파일들을 다시 봅니다. **기본은 관찰 모드 — 아무것도 차단하지 않고** 로그만 남깁니다 |
| ★ `scripts/claude-config-autocommit.sh` | `~/.claude` 자체를 git으로 관리 — 설정을 실험하고 **되돌릴 수 있게** 됩니다 |
| ★ `scripts/hook-profile.py` | 어떤 훅이 얼마나 느린지 측정. 훅이 늘면 매 프롬프트가 무거워지는데, **재보지 않으면 모릅니다** |
| ★ `scripts/memory-lint.py` | 자동 메모리의 무결성 점검 — 인덱스 미등재·깨진 링크. **인덱스에 없는 메모리는 회상되지 않습니다**(있는데 없는 것과 같음) |
| `scripts/instruction-audit.py` | 어댑터 드리프트(GEMINI.md·AGENTS.md가 CLAUDE.md보다 낡았는지) + 중복 자산 감사 |
| `scripts/skill-usage-stats.py` | 어떤 스킬이 실제로 쓰이는지 통계 → 안 쓰는 건 정리 |
| `scripts/memory-guard.sh` | 서브에이전트를 과하게 띄웠을 때 메모리 폭주를 감시 (macOS) |

---

## 4. 뭐가 들어있나

```
claude/
├── CLAUDE.md          ★ 제가 실제로 쓰는 전역 규칙 (개인 부분만 <플레이스홀더>)
├── CLAUDE.md.starter    처음이라면 이것부터 — 30~40줄 빈칸 채우기
├── prompts.md           상시 프롬프트 — 되묻기·병렬·레벨게이팅·프로젝트 시작
├── settings.json.example + settings.README.md   권한·훅·상태줄 배선 + 해설
├── statusline.sh        컨텍스트 잔량 상태줄 (80%·90% 경고)
├── memory/README.md     자동 메모리 스키마·운영 규칙 (내용은 개인이라 제외)
├── hooks/      (16)  훅 — 규칙을 "강제"로 바꾸는 장치
├── commands/    (5)  슬래시 커맨드 — /smart-handoff, /agents, /pipeline, /weekly-review
├── agents/      (6)  서브에이전트 — 번역·포맷·HTML추출·주소변환 등
├── scripts/    (19)  유틸 — secret-scan, note-lint/search, 세션 정리·추출, 훅 프로파일 등
└── skills/     (61)  범용 스킬 — note-save · claude-history-viewer 포함

docs/            개념 설명 8종 + 부록 3종
```

### 문서 (읽는 순서)

| # | 문서 | 언제 |
|---|---|---|
| 01 | [하네스란 무엇인가](docs/01_하네스란_무엇인가.md) | 처음. 개념과 6축 |
| 02 | [레벨 사다리와 자가진단](docs/02_레벨_사다리와_자가진단.md) | 내가 지금 어디쯤인지 |
| 03 | [CLAUDE.md 쓰는 법](docs/03_CLAUDE_md_쓰는_법.md) | 맥락을 잡을 때 — 대부분 여기서 시작 |
| 04 | [훅으로 강제하기](docs/04_훅으로_강제하기.md) | 문서 규칙이 안 지켜질 때 (L2→L3) |
| 05 | [스킬·커맨드·서브에이전트](docs/05_스킬_커맨드_서브에이전트.md) | 같은 작업을 3번 반복했을 때 |
| 06 | [컨텍스트 관리와 핸드오프](docs/06_컨텍스트_관리와_핸드오프.md) | 긴 세션에서 맥락이 증발할 때 |
| 07 | [안전 체크리스트](docs/07_안전_체크리스트.md) | 실제로 돌리기 전, 그리고 공개 배포 전 |
| **08** | **[세션과 맥락 관리 스택](docs/08_세션과_맥락_관리_스택.md)** | **★ 부품들이 어떻게 한 시스템으로 물려 도는지** |
| 부록A | [Claude Code 학습법](docs/부록A_Claude_Code_학습법.md) | Claude Code 자체를 배울 때 — **문서보다 바이너리가 정본인 경우** |
| 부록B | [GitHub 명령어집](docs/부록B_GitHub_명령어집.md) | `gh` 플래그가 기억 안 날 때 |
| 부록C | [폴더 이동 후 세션 복구](docs/부록C_폴더_이동_후_세션_복구.md) | `No conversation found…` 가 뜰 때 (한글 폴더 NFC/NFD) |

> 부록 3종은 원래 `CLAUDE.md` 안에 있던 절차를 **밖으로 뺀 것**입니다.
> 전역 `CLAUDE.md`는 모든 세션·모든 서브에이전트에 **전량 실리므로**, 자주 안 쓰는 절차를 거기 두면 매번 그 값을 치릅니다.
> 본문에는 트리거만 남기고 절차는 문서로 빼서 **"그 상황이 오면 그때 읽게"** 하는 패턴 — 이것 자체가 써먹을 만한 기법입니다.

설정 배선 해설은 [`claude/settings.README.md`](claude/settings.README.md)에 따로 있습니다.

### 스킬 61개 (분류)

| 분류 | 스킬 |
|---|---|
| **지식·세션 관리** | **`note-save`** — 저장 계약(폴더·파일명·frontmatter·인덱스 등재·lint·커밋)을 강제하는 유일 통로<br>**`claude-history-viewer`** — 과거 세션을 키워드·의미·하이브리드로 검색하고 그 자리에서 resume<br>`graphify` — 아무 입력이나 지식그래프 + HTML 리포트로 |
| **하네스 제작** | `hook-creator` `subagent-creator` `slash-command-creator` `find-skills` `skillsmp-search` |
| **오케스트레이션** | `agent-council` `framework-selection` `deep-agents-core/memory/orchestration` `goal-prompt-builder` |
| **브라우저·리서치** | `browser-automation` `cmux-browser` `aside-browser` `playwright-cli` `web-to-markdown` |
| **문서** | `markdown-formatter` `obsidian-markdown` `obsidian-bases` `json-canvas` `notion-to-obsidian` `medium-ko-guide` `hwpx`(한글) `pdf-resizer` `pdf-slide-viewer` |
| **미디어·멀티모달** | `gemini-video-analysis` `gemini-agentic-vision` `nano-banana-pro` `openai-gpt-image-2` `elevenlabs-stt` `whisper-subtitle` `srt-ko-translator` `youtube-download` `deepseek-ocr` |
| **개발·배포** | `git-manager` `git-worktree` `claude-github-actions` `viteplus` `netlify-deploy` `slidev-master` |
| **타 모델 연동** | `codex-with-claudecode` `gemini-with-claudecode` |
| **LangChain 계열** | `langchain-*`(4) `langgraph-*`(3) `langsmith-*`(3) |
| **macOS·기타** | `macos-file-tags` `macos-notification-clearer` `lobe-icons` `raycast-extension-creator` `raycast-script-command` `korean-address-romanizer` |

---

## 5. 안 들어있는 것 (그리고 왜)

정직하게 밝힙니다. 제 실제 환경에는 스킬이 **206개** 있지만, 여기엔 **61개**만 넣었습니다.
나머지 145개를 왜 뺐는지가 오히려 참고가 되실 겁니다 — **남에게 줄 수 있는 자산과 나만 쓸 수 있는 자산의 경계**가 이렇게 생깁니다.

| 뺀 것 | 개수 | 이유 |
|---|---:|---|
| Google Workspace 계열 (`gws-*`·`recipe-*`·`persona-*`) | 92 | **개인 OAuth 토큰과 전용 CLI에 묶여** 있어 남의 환경에서 안 돕니다. 제가 만든 것도 아닌 제3자 플러그인 제공물입니다 |
| 개인 계정에 묶인 자체 도구 (메일·메신저·캘린더·증권·게시판 등) | 20 | **개인 계정 인증이 전제.** 토큰 파일·쿠키가 스킬 폴더 안에 들어 있어 파일 단위로 제외했습니다 (gitignore로 가린 게 아니라 **애초에 복사하지 않았습니다**) |
| 개인 프로젝트·고객사 전용 | 8 | 계약·프라이버시. 특정 시험 문제 처리기, 특정 커머스 상세페이지 생성기 같은 것들 |
| 런타임 작업 산출물 | 6 | 스킬처럼 보이지만 실은 캐시입니다 (하나는 27MB) |
| 개인 인프라 의존 | 6 | 상시 떠 있는 로컬 프록시·특정 터미널 앱이 있어야 돕니다 |
| 약관·윤리 회색지대 | 2 | 워터마크 제거류 — 공개 배포엔 넣지 않습니다 |
| 유료앱 의존·용량 과다 | 6 | 하나는 **779MB**였습니다 |
| 지식기반 **내용물**·메모리 100여 개 | — | 개인 기록입니다. **시스템(스킬·스크립트·스키마)은 전부 넣었으니** 폴더만 만들면 바로 돕니다 |

> `scripts/note-lint.py`·`note-search.py`는 `NOTES_DIR` 환경변수만 지정하면 바로 동작합니다 (기본 `~/notes`).
> `scripts/migrate-claude-project-paths.py`·`rename-session.py`는 **폴더를 옮긴 뒤 과거 세션을 `--resume`으로 못 여는 문제**를 고치는 도구입니다. macOS 한글 경로의 NFC/NFD 함정까지 처리합니다.

---

## 6. 쓰기 전에 꼭 읽어주세요

> [!warning] 남의 설정을 통째로 복사하면 관리가 안 됩니다
> 제 폴더가 복잡해 보이는 건 **결과**지 시작점이 아닙니다. "이건 3번 했으니 스킬로 빼자", "이건 3번 실수했으니 규칙으로 박자"를 1년간 쌓은 겁니다.
> **레벨 1부터 하나씩**, 각 단계에서 뭐가 좋아졌는지 체감하면서 올라가세요. 안 쓰는 설정은 있는 것보다 없는 게 낫습니다.

- **훅은 실제로 명령을 차단합니다.** 무슨 일을 하는지 모르는 훅은 켜지 마세요. 전부 평문 셸/파이썬이니 열어서 읽어보실 수 있습니다.
- **훅 파일을 복사하는 것과 배선하는 것은 다릅니다.** `settings.json`에 등록하지 않으면 아무 일도 일어나지 않습니다.
- **API 키가 필요한 스킬이 있습니다** (`GEMINI_API_KEY`, `ELEVENLABS_API_KEY`, `OPENAI_API_KEY` 등). 전부 **환경변수로만** 읽습니다. 이 저장소엔 키가 없습니다.
- 공개 저장소에 올리기 전엔 `scripts/secret-scan.sh --public <폴더>`를 한 번 돌리세요. 이 저장소도 그렇게 검사하고 올렸습니다.

### 운영체제별

| | 상태 |
|---|---|
| **macOS** | 기준 환경입니다. 전부 동작합니다 |
| **Linux** | 대부분 동작합니다. 알림(`stop-notify.sh`)은 `osascript` 대신 `notify-send` 로 바꾸셔야 합니다. `memory-guard.sh`·`macos-*` 스킬은 macOS 전용입니다 |
| **Windows** | **셸 훅(`.sh`)이 그대로는 동작하지 않습니다.** 선택지는 둘입니다 — ① **WSL2에서 Claude Code를 쓰면** 대부분 그대로 돕니다(권장) ② 네이티브로 쓰신다면 `.py` 훅만 켜세요(`danger-guard`·`shared-config-guard`·`session-boundary-advisor`·`compact-reinject`·`skill-router`·`quality-gate` 는 파이썬이라 동작합니다). 경로는 `~` 대신 `%USERPROFILE%` 를 쓰고, `settings.json` 의 `command` 를 `python` 으로 지정하세요 |

> Windows 사용자시라면 설치할 때 Claude에게 **"나 윈도우인데 안 되는 것부터 알려줘"** 라고 먼저 말하세요.
> `SETUP_클로드에게.md` 가 OS를 먼저 진단하고 안 되는 항목을 걸러냅니다.

---

## 7. 기여 · 문의

**이 저장소는 fork 되라고 만들었습니다.** Star 보다 **여러분 버전**이 생기는 게 이 설정의 목적에 맞습니다.

- 🍴 **fork 해서 당신 것으로 고치세요.** 그게 정상적인 사용법입니다. 잘 쓰고 계시면 어떻게 고쳤는지 이슈로 알려주시면 반갑습니다
- 🐛 **"이 훅이 내 환경에선 이렇게 깨졌다"** — 제일 도움이 되는 제보입니다. OS·에러 메시지만 붙여주셔도 충분합니다
- 🧩 **당신이 만든 훅·스킬 1개**를 PR로 보내주셔도 좋습니다. 남의 환경에서도 도는지(개인 경로·계정이 안 박혔는지)만 봐주세요
- ❓ 설치가 막히면 이슈로 물어보세요. 같은 데서 막히는 분이 또 있습니다

---

- 만든 사람: **박준 (JoonLab)** — AI 강사/컨설턴트
- 라이선스: MIT (`LICENSE`)
- 이 설정 중 일부는 여러 오픈소스 하네스에서 배우고 제 방식으로 다시 만든 것입니다.
  참고한 것들: [oh-my-claudecode](https://github.com/yeachan-heo/oh-my-claudecode), [ouroboros](https://github.com/Q00/ouroboros), [lazycodex](https://github.com/code-yeongyu/lazycodex)

---

*"AI에게 일을 맡기는 게 아니라, AI가 일할 수 있는 환경을 만드는 것."*
