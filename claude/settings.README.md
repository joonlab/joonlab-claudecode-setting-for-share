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

## `permissions.ask` — 되돌리기 어려운 것

밖으로 나가는 행동은 자동 승인하지 마세요. `git push`, `npm publish`, 레포 생성 등.

## `hooks` — 각 훅이 언제 도는가

| 이벤트 | 훅 | 하는 일 |
|---|---|---|
| `UserPromptSubmit` | `skill-forced-eval.sh` | 매 프롬프트마다 "쓸 스킬을 먼저 평가하고 활성화하라"를 주입. **스킬 발동률이 눈에 띄게 올라갑니다** |
| | `agent-teams-reminder.sh` | 프롬프트에 "agent team" 이 보이면 팀 기반 병렬 절차를 상기 |
| | `check-unpaired-surrogates.py` | 깨진 유니코드(짝 없는 서로게이트)로 API 호출이 실패하는 걸 사전 차단 |
| `PreToolUse(AskUserQuestion)` | `validate-askuserquestion.sh` | 되묻기 도구를 빈 인자로 호출하면 **차단하고 올바른 형식을 알려줌** |
| `PreCompact` | `precompact-backup.sh` | 컨텍스트 압축 **직전** 대화 전문을 Markdown으로 백업 |
| `SessionStart` | `weekly-review-reminder.sh` | 마지막 주간 리뷰가 7일 넘었으면 알림 |
| `Stop` | `stop-notify.sh` | 응답이 끝나면 데스크톱 알림 (macOS) |

### 선택: 브라우저 탭 정리 훅

`cmux` 터미널을 쓰신다면 `PostToolUse`에 붙이세요. 조사 세션이 길어지면 브라우저 탭이 수백 개 쌓여 렉의 원인이 됩니다.

```json
"PostToolUse": [
  { "matcher": "Bash", "hooks": [
      { "type": "command", "command": "python3 ~/.claude/hooks/cmux-browser-gc.py" } ] }
]
```

## 주의

- **훅은 새 세션부터 적용됩니다.** 고쳤는데 안 먹으면 세션을 새로 여세요.
- 셸 훅 대부분이 `jq`를 씁니다: `brew install jq`
- 훅이 exit 2로 끝나면 그 도구 호출이 **차단**됩니다. 직접 만들 때 이걸 이용하세요 (`docs/04_훅으로_강제하기.md`).
