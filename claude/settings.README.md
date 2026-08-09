# settings.json 해설

JSON은 주석을 못 달아서 여기에 따로 씁니다. `settings.json.example`을 그대로 쓰지 말고, **본인 `~/.claude/settings.json`에 필요한 항목만 병합**하세요.

## `cleanupPeriodDays`

```json
"cleanupPeriodDays": 99999
```

대화 세션 파일(`~/.claude/projects/**/*.jsonl`)의 보존 기간입니다. 기본값이면 오래된 세션이 자동 삭제되어 **나중에 `--resume`으로 못 돌아갑니다.**

> ⚠️ `0`으로 두면 "즉시 삭제"로 동작하는 버그가 보고된 적이 있습니다. **0 대신 큰 수를 쓰세요.**
> 세션 기록은 나중에 "그때 그거 어떻게 했더라"를 되찾는 유일한 수단입니다.

## `permissions.deny` — 사고 방지선

여기 걸린 건 **AI가 아무리 필요하다고 판단해도 실행되지 않습니다.** 승인 팝업도 안 뜹니다.

| 항목 | 왜 |
|---|---|
| `rm` 계열 4종 | 삭제는 되돌릴 수 없습니다. 지워야 하면 **휴지통으로 이동**시키게 하세요 |
| `git push --force`, `git reset --hard` | 원격/로컬 히스토리를 날립니다 |
| `Read(**/.env)`, `token.json`, `.ssh/**` | AI가 키를 **읽어서 컨텍스트에 올리는 것 자체**를 막습니다. 컨텍스트에 올라가면 로그·백업·요약에 남습니다 |

> `deny`는 "문서로 하지 마"(레벨 2)를 **"물리적으로 못 함"(레벨 3)** 으로 바꾸는 장치입니다. 하네스의 핵심입니다.

## 최상위 옵션 (제 실사용값)

| 키 | 값 | 왜 |
|---|---|---|
| `language` | `"Korean"` | 응답 언어 고정 |
| `effortLevel` | `"xhigh"` | 추론 강도. 가볍게 쓰실 거면 낮추세요 |
| `theme` / `tui` | `"dark"` / `"fullscreen"` | 취향 |
| `verbose` | `true` | 도구 호출 내용을 다 보여줌. **훅을 만들 땐 켜두는 게 낫습니다** |
| `autoMemoryEnabled` | `true` | 자동 메모리. 스키마와 운영 규칙은 [`memory/README.md`](memory/README.md) |

## `permissions.ask` — 되돌리기 어려운 것

밖으로 나가는 행동은 자동 승인하지 마세요. `git push`, `npm publish`, 레포 생성 등.

## `hooks` — 각 훅이 언제 도는가

> `settings.json.example` 의 각 훅에는 `_level` 이라는 주석용 키를 넣어뒀습니다. Claude Code 는 무시하니
> 그대로 두셔도 되고, 지우셔도 됩니다.

| 이벤트 (matcher) | 훅 | 레벨 | 하는 일 |
|---|---|:--:|---|
| `UserPromptSubmit` | `skill-router.py` | L3 | 프롬프트를 보고 **관련 스킬 후보를 훅이 추려서** 넘김. 판단만 모델이 함 |
| | `skill-forced-eval.sh` | L3 | 위의 **구버전**(단순 지시문 주입). **둘 중 하나만 켜세요** |
| | `agent-teams-reminder.sh` | L3 | 병렬 작업 요청 시 절차 상기 |
| | `check-unpaired-surrogates.py` | L1 | 깨진 유니코드로 API 호출이 실패하는 걸 사전 차단 |
| | `session-boundary-advisor.py` | L2 | 컨텍스트 65%·80%에서 **"끊을까 이어갈까"** 신호 (구간당 1회) |
| | `compact-reinject.py --userpromptsubmit` | L2 | 압축 직후 1회, 무엇이 날아갔는지 확인 |
| `PostCompact` | `compact-reinject.py --postcompact` | L2 | **플래그만 남김** — 아래 설명 참조 |
| `PreToolUse(*)` | `check-unpaired-surrogates.py --pretooluse` | L1 | 도구 인자까지 검사 |
| `PreToolUse(Bash)` | **`danger-guard.py`** | **L1 ★** | 되돌릴 수 없는 명령을 거부/되물음/통과 3단으로 게이팅 |
| `PreToolUse(Read\|Edit\|Write\|NotebookEdit)` | **`danger-guard.py`** | **L1 ★** | 머신 크리덴셜 파일 접근 검사 |
| `PreToolUse(Edit\|Write\|NotebookEdit)` | `shared-config-guard.py` | L1 | 세션 간 lost update 차단 |
| `PreToolUse(AskUserQuestion)` | `validate-askuserquestion.sh` | L3 | 되묻기 도구를 잘못 호출하면 차단하고 형식을 알려줌 |
| `PostToolUse(Read\|Edit\|Write\|NotebookEdit)` | `shared-config-guard.py` | L1 | 위의 **짝** — 해시 기록 |
| `PostToolUse(Edit\|Write\|NotebookEdit)` | `quality-gate.py` | L3 | 편집 직후 문법 검사 (ruff·shellcheck·biome) |
| `PreCompact(manual/auto)` | `precompact-backup.sh` | L1 | 압축 **직전** 대화 전문을 Markdown으로 백업 |
| `SessionStart` | `weekly-review-reminder.sh` | L4 | 마지막 주간 리뷰가 7일 넘었으면 알림 |
| `Stop` | `stop-notify.sh` | L2 | 응답이 끝나면 데스크톱 알림 (macOS) |
| | `session-quality-gate.py` | L4 | 턴 종료 시 품질 확인. **관찰 모드 — 차단하지 않음** |

### ⚠️ 짝으로 걸어야 하는 훅이 둘 있습니다

한쪽만 걸면 **동작하지 않거나, 더 나쁘게는 오탐으로 편집이 막힙니다.**

**① `compact-reinject.py` — `PostCompact` + `UserPromptSubmit`**

`PostCompact` 훅은 **컨텍스트를 주입할 수 없습니다.** `additionalContext` 를 지원하는 이벤트 목록에 `PostCompact` 가 없어서(바이너리 확인), 낼 수 있는 건 사용자용 경고 메시지뿐입니다.
그래서 `PostCompact` 는 **플래그만 남기고**, `UserPromptSubmit` 이 다음 턴에 그 플래그를 읽어 1회 주입하고 지웁니다.
→ **`PostCompact` 만 걸면 아무 일도 안 일어납니다.**

**② `shared-config-guard.py` — `PreToolUse` + `PostToolUse`**

`PostToolUse` 가 파일 해시를 기록하고, `PreToolUse` 가 그 기록과 현재 해시를 비교합니다.
→ **`Post` 를 빠뜨리면 기록이 없어 비교가 어긋나고, 정상 편집이 막힐 수 있습니다.**

### 선택: 브라우저 탭 정리 훅

`cmux` 터미널을 쓰신다면 `PostToolUse`에 붙이세요. 조사 세션이 길어지면 브라우저 탭이 수백 개 쌓여 렉의 원인이 됩니다.

```json
"PostToolUse": [
  { "matcher": "Bash", "hooks": [
      { "type": "command", "command": "python3 ~/.claude/hooks/cmux-browser-gc.py" } ] }
]
```

### 훅이 늘어나면 재보세요

훅은 **매 프롬프트·매 도구 호출마다** 돕니다. 하나하나는 가벼워도 쌓이면 체감됩니다.

```bash
python3 ~/.claude/scripts/hook-profile.py
```

어떤 훅이 얼마나 걸리는지 뽑아줍니다. **재보지 않으면 어느 게 무거운지 모릅니다.**

## `statusLine` — 컨텍스트 잔량을 늘 보이게

```json
"statusLine": { "type": "command", "command": "~/.claude/statusline.sh", "padding": 0 }
```

`claude/statusline.sh`를 `~/.claude/statusline.sh`로 복사하고 `chmod +x` 하세요.
컨텍스트 사용률이 **80%·90%에서 경고**로 바뀝니다 (스크립트 상단 `ALERT_THRESHOLD_1/2`에서 조절).

> 이게 있으면 "언제 `/smart-handoff` 하고 compact 할지"를 **감이 아니라 숫자로** 판단하게 됩니다.
> 사용량 표시는 `scripts/fetch-usage.sh`·`fetch-realtime.sh`를 함께 `~/.claude/scripts/`에 두어야 동작합니다.

## `enabledPlugins` — 플러그인

`/plugin` 으로 설치하면 여기에 등록됩니다. `settings.json.example` 에서는 뺐습니다 —
**설치하지도 않은 플러그인 이름이 설정에 남아 있으면 혼란만 줍니다.** 필요한 걸 직접 설치하세요.
LSP 플러그인(typescript·pyright)은 **해당 언어를 쓰실 때만.**

## 주의

- **훅은 새 세션부터 적용됩니다.** 고쳤는데 안 먹으면 세션을 새로 여세요.
- **파일을 복사하는 것과 배선하는 것은 다릅니다.** `~/.claude/hooks/` 에 파일이 있어도 `settings.json` 에 등록하지 않으면 **아무 일도 일어나지 않습니다.** "설치했는데 안 되는데요"의 대부분이 이겁니다.
- 셸 훅 대부분이 `jq`를 씁니다: `brew install jq`
- 파이썬 훅은 `python3` 로 배선합니다. 가상환경을 쓰신다면 **절대경로**로 지정하는 게 안전합니다 (훅은 여러분 셸 환경을 그대로 물려받지 않을 수 있습니다).
- 훅이 exit 2로 끝나면 그 도구 호출이 **차단**됩니다. 직접 만들 때 이걸 이용하세요 (`docs/04_훅으로_강제하기.md`).
- **`PreCompact`는 `manual`과 `auto` 두 matcher를 각각 등록해야 합니다.** 하나만 걸면 자동 압축 때는 백업이 안 됩니다 — 정작 백업이 제일 필요한 순간이 자동 압축입니다.
- **`timeout` 을 넉넉히 주지 마세요.** 훅이 매달리면 그 시간만큼 여러분이 기다립니다. 예제의 값(5~20초)이 실사용 기준입니다.
