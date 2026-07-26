# joonlab-claudecode-setting-for-share

> **1년 넘게 매일 쓰면서 쌓인 Claude Code 하네스 설정 한 벌.**
> 개인적인 것 · 민감한 것 · 특정 프로젝트에만 쓰는 것만 빼고 대부분 그대로 공개합니다.

Claude Code를 "질문하면 답해주는 챗봇"으로 쓰다가, **"내 규칙 안에서 알아서 일하는 시스템"** 으로 넘어가려는 분들을 위한 설정 모음입니다.
**전역 `CLAUDE.md` 실물(일반화판)** · 훅 9개 · 커맨드 5개 · 서브에이전트 6개 · 유틸 스크립트 11개 · 상태줄 · 메모리 스키마 · 범용 스킬 **58개**가 들어 있습니다.

> 원칙: **제가 실제로 쓰는 걸 거의 그대로 옮기고, 개인·민감한 것만 일반화**했습니다.
> "좋아 보이는 걸 새로 만든 것"이 아니라 "매일 돌아가고 있는 것"입니다.

---

## 0. 먼저 — 하네스가 뭔가요

```
에이전트 = 모델 + 하네스
```

모델(Claude)은 이미 똑똑합니다. 그런데 똑똑한 사람을 새로 뽑아놓고 **아무 안내도, 규칙도, 결재선도 없이** 일을 시키면 어떻게 될까요? 매번 다르게 일하고, 물어봐야 할 걸 혼자 판단하고, 사고를 쳐도 아무도 못 막습니다.

**하네스는 그 안내·규칙·결재선입니다.** 마구(馬具)라는 뜻 그대로, 힘을 없애는 게 아니라 **힘이 원하는 방향으로 나가게** 하는 장치예요.

이 레포는 하네스를 6개 축으로 나눠 관리합니다.

| 축 | 뭘 정하는가 | 이 레포에서 |
|---|---|---|
| ① **구조** | 에이전트를 몇 개, 어떻게 배치할지 | `claude/agents/`, `examples/` |
| ② **맥락** | AI가 뭘 알고 시작하는지 | **`claude/CLAUDE.md`**, `memory/`, 스킬 |
| ③ **계획** | "해줘" 대신 단계를 나누는 법 | `claude/prompts.md`, `goal-prompt-builder`, `docs/` |
| ④ **실행** | 어떤 도구(MCP·스킬)로 실제 일하는지 | `claude/skills/` 58개 |
| ⑤ **검증** | 만든 AI 말고 **다른 눈**으로 확인 | `agent-council`, 훅, `secret-scan.sh` |
| ⑥ **개선** | 로그를 쌓아 시스템이 스스로 나아짐 | `note-save`+`llms.txt`, `/weekly-review`, `instruction-audit.py`, `skill-usage-stats.py` |

> **한 줄 원칙**: 만들어놓기만 하면 **레벨 2**, 시스템이 규칙을 **강제하면 레벨 3**, 시스템이 **스스로를 고치면 레벨 4**.
> 문서에 "하지 마"라고 적는 것과, 훅이 실제로 막는 것은 완전히 다른 단계입니다.

---

## 1. 설치 — 손으로 하지 말고 Claude에게 시키세요

> **파일을 직접 옮기지 마세요.** 사람이 손으로 복사하면 ① 기존 설정과 충돌하고 ② 뭐가 왜 들어왔는지 몰라서 ③ 결국 관리를 못 하게 됩니다.
> 이 저장소에는 **`SETUP_클로드에게.md`** — *사람이 아니라 Claude가 읽는 설치 지시서* — 가 들어 있습니다. 진단·백업·레벨 선택·충돌 처리·스모크 테스트까지 전부 그 안에 적혀 있어요.
> 여러분은 **아래 문장 하나만 복사해서 붙여넣으면** 됩니다.

### 🅰️ GitHub에서 받은 경우

```bash
git clone https://github.com/joonlab/joonlab-claudecode-setting-for-share.git
cd joonlab-claudecode-setting-for-share
claude
```

그리고 Claude에게 **이 문장 그대로**:

```
SETUP_클로드에게.md 를 읽고, 내 환경에 맞게 단계적으로 설치해줘.

전부 한 번에 넣지 말고 레벨을 구분해서, 각 단계마다 AskUserQuestion으로 나에게 물어보고 진행해.
기존 내 설정은 절대 덮어쓰지 말고, 충돌하면 어떻게 다른지 보여주고 나한테 물어봐.
설치 끝나면 실제로 작동하는지 스모크 테스트까지 하고, 되돌리는 방법도 알려줘.
```

> `git`이 없거나 터미널이 어색하시면, **클론도 Claude에게 시키면 됩니다.** 아무 폴더에서 `claude`를 연 뒤:
> ```
> https://github.com/joonlab/joonlab-claudecode-setting-for-share
>
> 위 레포를 적당한 위치에 clone 받고, 그 안의 SETUP_클로드에게.md 를 읽고
> 내 환경에 맞게 단계적으로 설치해줘. 각 단계마다 AskUserQuestion으로 나한테 물어보고 진행해.
> ```

### 🅱️ zip 파일로 받은 경우

압축을 푼 **폴더 경로**(zip 파일 경로 말고)를 알려주는 게 제일 확실합니다. 아무 곳에서 `claude`를 열고:

```
/Users/내이름/Downloads/joonlab-claudecode-setting-for-share

위 폴더에 Claude Code 하네스 설정 모음이 들어있어.
그 안의 SETUP_클로드에게.md 를 읽고, 내 환경에 맞게 단계적으로 설치해줘.

전부 한 번에 넣지 말고 레벨을 구분해서, 각 단계마다 AskUserQuestion으로 나에게 물어보고 진행해.
기존 내 설정은 절대 덮어쓰지 말고, 충돌하면 어떻게 다른지 보여주고 나한테 물어봐.
```

<details>
<summary>폴더 경로 알아내는 법</summary>

- **macOS**: Finder에서 폴더를 **우클릭 → `Option`(⌥) 키를 꾹 누르면** 메뉴가 `경로 이름으로 복사`(영문 `Copy as Pathname`)로 바뀝니다
- **Windows**: 폴더 우클릭 → `경로로 복사`
- 압축을 아직 안 푸셨다면 zip 경로를 주면서 *"이 압축 풀고 나서"* 라고 하셔도 됩니다

</details>

### 그다음 Claude가 하는 일

```
① 지금 내 ~/.claude 상태 진단 (뭐가 이미 있는지, OS는 뭔지, jq는 있는지)
② 통째로 백업 (되돌리는 명령까지 알려줌)
③ 레벨 1~4 중 어디까지 넣을지 물어봄 → 각 항목도 한 번 더 물어봄
④ 선택한 것만 설치 (같은 이름 파일은 덮어쓰지 않고 옆에 두고 비교)
⑤ 실제로 작동하는지 스모크 테스트
⑥ "다음에 올릴 레벨 1개" 추천
```

> 스크립트로 한 번에 넣고 싶다면 `./install.sh --level 1 --dry-run` 으로 먼저 확인한 뒤 `--dry-run`을 빼세요.
> 하지만 **처음이라면 위 문장을 강력히 권합니다.**

---

### 상황별로 이렇게 말하시면 됩니다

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

## 2. 레벨별 도입 순서 (★ 이게 이 레포의 핵심)

**한 번에 다 넣지 마세요.** 저도 1년에 걸쳐 하나씩 쌓았습니다. 아래 순서대로 가면 각 단계에서 "무엇이 좋아졌는지"가 체감됩니다.

### 🟢 레벨 1 — 사고 방지 (오늘 당장, 10분)

> "AI가 사고 치는 걸 먼저 막는다. 생산성은 그 다음."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| `settings.json.example`의 `permissions.deny` | `rm -rf`·`sudo rm`·`git reset --hard` 등이 **거부**됨 (승인 팝업도 안 뜸). 인자 없는 `rm`까지 막고 싶으면 항목을 추가하세요 |
| `hooks/precompact-backup.sh` | 컨텍스트가 압축되기 직전 대화 전문이 **Markdown으로 자동 백업**. 날려먹고 후회하는 일이 사라짐 |
| `scripts/secret-scan.sh` | 공개 배포·커밋 전에 **API 키·이메일·전화번호**가 섞였는지 검사. `--public <폴더>`로 배포 직전 게이트 |
| `statusline.sh` | 컨텍스트 잔량이 늘 보이고 80%·90%에 경고. "언제 핸드오프할지"를 감이 아니라 숫자로 판단 |

### 🔵 레벨 2 — 맥락 관리 (첫 주)

> "AI가 매번 처음부터 시작하지 않게 한다."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| **`CLAUDE.md`** (실물) 또는 `CLAUDE.md.starter` | "여긴 뭐 하는 곳이고, 뭘 하면 안 되고, 어떻게 보고해라"가 매 세션 고정됨. **처음이면 starter부터** |
| `memory/README.md` | 자동 메모리를 스키마로 관리 — 규칙은 CLAUDE.md, 사실은 메모리, 지식은 노트 |
| `prompts.md` | 되묻기·병렬·프로젝트 시작 등 **설정 안 바꾸고 오늘부터** 쓰는 것들 |
| `commands/smart-handoff.md` | 긴 세션을 **작업 블록 단위로 압축**해 넘김. compact 때 맥락이 통째로 증발하는 걸 막음 |
| `commands/smart-handoff-parallel.md` | 위의 병렬판 — 블록별로 서브에이전트가 동시에 압축하고, **merge verifier가 손실을 먼저 검출** |
| `skills/claude-history-viewer` | 과거 세션을 **검색해서 다시 찾을 수 있게** 됨. 이름·태그를 붙이면 의미 검색 대상이 됨 |
| `hooks/stop-notify.sh` | 긴 작업이 끝나면 알림. 화면 붙잡고 기다릴 필요 없음 |

### 🟡 레벨 3 — 강제와 병렬 (익숙해진 뒤)

> "지키는 것보다 어기는 게 어렵게 만든다."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| `hooks/skill-forced-eval.sh` | 매 프롬프트마다 **"어떤 스킬을 쓸지 먼저 평가하고 활성화하라"** 를 강제. 스킬을 만들어놓고 안 쓰는 문제가 사라짐 (발동률 20%→84%, Scott Spence 조사) |
| `hooks/validate-askuserquestion.sh` | AI가 되묻는 도구를 잘못 호출하면 **차단하고 올바른 형식을 알려줌** |
| `hooks/agent-teams-reminder.sh` | 프롬프트에 **`agent team(s)`** (영문)이 들어가면 팀 기반 병렬 절차를 상기시킴. `subagent`/`서브에이전트`가 같이 있으면 건너뜀 |
| `commands/agents.md`, `commands/pipeline.md` | 여러 에이전트를 팀으로 굴리는 표준 절차 |
| `agents/*.md` | 특정 작업 전용 서브에이전트 6종 (번역·포맷·추출 등) |

### 🟣 레벨 4 — 자가 개선 (한 달 뒤)

> "시스템이 시스템을 고친다."

| 넣을 것 | 켜지면 이렇게 됩니다 |
|---|---|
| **`skills/note-save`** + `scripts/note-lint.py`·`note-search.py` | 작업이 끝나면 AI가 **"노트에 저장할까요?"라고 먼저 물어봄.** 저장 시 인덱스 등재·검증·커밋까지 계약으로 강제 → 지식이 실제로 쌓임 |
| `commands/weekly-review.md` | 주 1회 지난 작업을 집계해 **"3번 반복한 건 스킬로, 3번 실수한 건 규칙으로"** 를 판단 |
| `scripts/instruction-audit.py` | **어댑터 드리프트**(GEMINI.md·AGENTS.md가 CLAUDE.md보다 낡았는지) + **중복 자산**(커맨드 파일 SHA-256 동일, 커맨드↔스킬 이름 충돌) 감사 |
| `scripts/skill-usage-stats.py` | 어떤 스킬이 실제로 쓰이는지 통계 → 안 쓰는 건 정리 |
| `scripts/memory-guard.sh` | 서브에이전트를 과하게 띄웠을 때 메모리 폭주를 감시 (macOS) |

---

## 3. 뭐가 들어있나

```
claude/
├── CLAUDE.md          ★ 제가 실제로 쓰는 전역 규칙 (개인 부분만 <플레이스홀더>)
├── CLAUDE.md.starter    처음이라면 이것부터 — 30~40줄 빈칸 채우기
├── prompts.md           상시 프롬프트 — 되묻기·병렬·레벨게이팅·프로젝트 시작
├── settings.json.example + settings.README.md   권한·훅·상태줄 배선 + 해설
├── statusline.sh        컨텍스트 잔량 상태줄 (80%·90% 경고)
├── memory/README.md     자동 메모리 스키마·운영 규칙 (내용은 개인이라 제외)
├── hooks/       (9)  훅 — 규칙을 "강제"로 바꾸는 장치
├── commands/    (5)  슬래시 커맨드 — /smart-handoff, /agents, /pipeline, /weekly-review
├── agents/      (6)  서브에이전트 — 번역·포맷·HTML추출·주소변환 등
├── scripts/    (11)  유틸 — secret-scan, note-lint/search, instruction-audit, 세션 마이그레이션 등
└── skills/     (58)  범용 스킬 (아래) — note-save · claude-history-viewer 포함

examples/
└── founder-os-harness-kit/   프로젝트 1개짜리 최소 하네스 완제품 (그대로 복사해 쓰는 용)

docs/            개념 설명 — 하네스가 뭔지부터 훅 만드는 법까지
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
| **08** | **[세션과 맥락 관리 스택](docs/08_세션과_맥락_관리_스택.md)** | **★ 부품들이 어떻게 한 시스템으로 물려 도는지 — 실제 운영 방식** |

설정 배선 해설은 [`claude/settings.README.md`](claude/settings.README.md)에 따로 있습니다.

### 스킬 58개 (분류)

| 분류 | 스킬 |
|---|---|
| **지식·세션 관리** | **`note-save`** — 저장 계약(폴더·파일명·frontmatter·llms.txt 등재·lint·커밋)을 강제하는 유일 통로<br>**`claude-history-viewer`** — 과거 세션을 키워드·의미·하이브리드로 검색하고 그 자리에서 resume (로컬 서버+웹뷰어) |
| **오케스트레이션** | `agent-council` `framework-selection` `deep-agents-core/memory/orchestration` `goal-prompt-builder` |
| **하네스 제작** | `hook-creator` `subagent-creator` `slash-command-creator` |
| **브라우저·리서치** | `browser-automation` `cmux-browser` `aside-browser` `playwright-cli` `web-to-markdown` |
| **문서** | `markdown-formatter` `obsidian-markdown` `obsidian-bases` `json-canvas` `notion-to-obsidian` `medium-ko-guide` `hwpx`(한글) `pdf-resizer` `pdf-slide-viewer` |
| **미디어·멀티모달** | `gemini-video-analysis` `gemini-agentic-vision` `nano-banana-pro` `openai-gpt-image-2` `elevenlabs-stt` `whisper-subtitle` `srt-ko-translator` `youtube-download` `deepseek-ocr` |
| **개발·배포** | `git-manager` `git-worktree` `claude-github-actions` `viteplus` `netlify-deploy` `slidev-master` |
| **타 모델 연동** | `codex-with-claudecode` `gemini-with-claudecode` |
| **LangChain 계열** | `langchain-*`(4) `langgraph-*`(3) `langsmith-*`(3) |
| **macOS·기타** | `macos-file-tags` `macos-notification-clearer` `lobe-icons` `raycast-extension-creator` `raycast-script-command` `korean-address-romanizer` |

---

## 4. 안 들어있는 것 (그리고 왜)

정직하게 밝힙니다. 제 실제 환경에는 스킬이 200개 넘게 있지만, 여기엔 58개만 넣었습니다.

| 뺀 것 | 이유 |
|---|---|
| Gmail·Google Workspace·Drive·Calendar 스킬 40여 종 | **개인 OAuth 토큰과 전용 CLI에 묶여** 있어 남의 환경에서 안 돕니다 |
| 카카오톡·타임트리·패들릿·KRX 등 자체 리버스 엔지니어링 도구 | **개인 계정 인증**이 전제. 공개하면 오작동·오남용 위험 |
| 지식기반 **내용물**(제 노트 수백 편)·메모리 100여 개 | 개인 기록입니다. **시스템(스킬·스크립트·스키마)은 전부 넣었으니** 폴더만 만들면 바로 돕니다 |
| 집 맥 원격제어·개인 디렉토리 동기화·GUI 매크로 | 제 환경 구조에 종속 |
| 고객사 전용 템플릿, 개인 글쓰기 하네스 | 계약·프라이버시 |
| 개인 용어집·평가 픽스처 | 실명이 들어 있어 **범용 템플릿으로 교체**했습니다 |
| 업무 페르소나 10종, Orca 오케스트레이션 스킬 | 제가 만든 게 아닌 **제3자 플러그인 제공물**이고, 제외한 `gws` CLI에 의존해 여기선 동작하지 않습니다 |

> `scripts/note-lint.py`·`note-search.py`는 `NOTES_DIR` 환경변수만 지정하면 바로 동작합니다 (기본 `~/notes`).
> `scripts/migrate-claude-project-paths.py`·`rename-session.py`는 **폴더를 옮긴 뒤 과거 세션을 `--resume`으로 못 여는 문제**를 고치는 도구입니다. macOS 한글 경로의 NFC/NFD 함정까지 처리합니다.

---

## 5. 쓰기 전에 꼭 읽어주세요

> [!warning] 남의 설정을 통째로 복사하면 관리가 안 됩니다
> 제 폴더가 복잡해 보이는 건 **결과**지 시작점이 아닙니다. "이건 3번 했으니 스킬로 빼자", "이건 3번 실수했으니 규칙으로 박자"를 1년간 쌓은 겁니다.
> **레벨 1부터 하나씩**, 각 단계에서 뭐가 좋아졌는지 체감하면서 올라가세요. 안 쓰는 설정은 있는 것보다 없는 게 낫습니다.

- **훅은 실제로 명령을 차단합니다.** 무슨 일을 하는지 모르는 훅은 켜지 마세요. 전부 평문 셸/파이썬이니 열어서 읽어보실 수 있습니다.
- **API 키가 필요한 스킬이 있습니다** (`GEMINI_API_KEY`, `ELEVENLABS_API_KEY`, `OPENAI_API_KEY` 등). 전부 **환경변수로만** 읽습니다. 이 레포엔 키가 없습니다.
- **macOS 기준**으로 만들어졌습니다. Linux는 대부분 동작하고, Windows는 훅 일부가 안 됩니다.
- 공개 저장소에 올리기 전엔 `scripts/secret-scan.sh --public <폴더>`를 한 번 돌리세요. 이 레포도 그렇게 검사하고 올렸습니다.

---

## 6. 기여 · 문의

이슈·PR 환영합니다. 특히 **"이 훅이 내 환경에선 이렇게 깨졌다"** 같은 제보가 제일 도움이 됩니다.

- 만든 사람: **박준 (JoonLab)** — AI 강사/컨설턴트
- 라이선스: MIT (`LICENSE`)
- 이 설정 중 일부는 여러 오픈소스 하네스에서 배우고 제 방식으로 다시 만든 것입니다.
  참고한 것들: [oh-my-claudecode](https://github.com/yeachan-heo/oh-my-claudecode), [ouroboros](https://github.com/Q00/ouroboros), [lazycodex](https://github.com/code-yeongyu/lazycodex)

---

*"AI에게 일을 맡기는 게 아니라, AI가 일할 수 있는 환경을 만드는 것."*
