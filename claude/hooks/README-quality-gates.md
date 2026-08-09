# 코드 품질 게이트 & 위험 명령 가드 (2026-07-29 도입)

Claude Code 훅으로 (1) 편집한 코드를 검사하고 (2) 되돌릴 수 없는 명령을 사전에 거른다.
설계 근거는 전부 이 맥에서 실측한 수치다 — 추정으로 정한 값이 없다.

## 무엇이 도는가

| 훅 | 이벤트 / matcher | 하는 일 | 실측 |
|---|---|---|---|
| `quality-gate.py` | PostToolUse · `Edit\|Write\|NotebookEdit` | 편집한 파일 1개 검사. Python은 구문오류(E9), Shell은 shellcheck error, TS는 biome | 19ms |
| `danger-guard.py` | PreToolUse · `Bash` / `Read\|Edit\|Write\|NotebookEdit` | 파괴 명령·머신 크리덴셜 접근을 deny/ask | 18ms |
| `session-quality-gate.py` | Stop | 이번 턴에 고친 파일만 전체 룰셋으로 검사 (**현재 관찰 모드 — 차단 안 함**) | 31ms |
| `hook-profile.py` | (온디맨드 스크립트) | 배선된 모든 훅의 실행시간·출력량 측정 | — |

## 왜 이렇게 설계했는가

**편집 시점에는 구문오류만 본다.** 멀티스텝 편집에는 "지금은 틀렸지만 곧 맞아질" 중간 상태가
정상적으로 존재한다. edit 1에서 import를 추가하고 edit 2에서 쓰는 흐름을 F401(unused import)로
지적하면 Claude가 방금 추가한 걸 지우는 진동이 난다. 실측으로 확인했다 —
`def f(a): return helper(a)` (helper 미정의)에 대해 **E9는 오탐 0, F821은 오탐 발생**.
기존 `~/.claude`의 .py 전체에 대해서도 E9는 통과했지만 기본 룰셋은 84건을 뱉었다.
구문오류는 정당한 중간 상태가 존재하지 않는 유일한 범주다.

**자동 포맷은 옵트인한 프로젝트에서만 한다.** `ruff format`을 기존 파일에 적용하면
손대지도 않은 파일에서 수십~수백 줄이 바뀐다(실측: 두 파일에서 95줄·86줄). 대량 diff가
생기고, 파일이 재작성되면 Claude의 파일 뷰가 낡아 다음 Edit의 old_string 매칭이 깨진다.
그래서 `ruff.toml` / `pyproject.toml[tool.ruff]` / `biome.json`이 있는 곳에서만 포맷한다.

**명령을 '언급'하는 것과 '실행'하는 것을 구분한다.** `echo "rm -rf ~/.claude"`나
`grep "git reset --hard"`는 막지 않는다. 위험 패턴을 명령 문자열 아무 데서나 찾지 않고
**그 세그먼트의 명령어 자리**를 본다.

**Stop 게이트는 관찰 모드로 시작한다.** Stop 훅으로 턴을 차단하면 루프가 날 수 있고,
훅을 여러 개 쓰는 환경은 그 조건을 쉽게 갖춘다 — Stop 훅이 여럿이거나, UserPromptSubmit 훅이 많아
(시스템 리마인더가 끼면 `stop_hook_active` 가 전파되지 않는 알려진 버그), 백그라운드 작업을
'미완료'로 오판하는 경우다. 그래서 처음 2주는 **아무것도 차단하지 않고** 데이터만 모으고,
`would_block` 카운터를 보고 차단으로 바꿀지 판단한다.

> 켜자마자 차단부터 하지 않는 것 — 이게 게이트를 오래 살리는 법이다. 오탐으로 한 번 크게 막히면
> 사람은 그 게이트를 영영 꺼버린다.

## 무엇을 막는가 (danger-guard)

문서에만 있고 강제되지 않던 규칙들을 실제로 강제한다.

**deny** — 정당한 사유가 없는 것
- `~/.claude` 자체, 그리고 `projects` `skills` `hooks` `settings.json` 등 복구 불가 자산의 삭제·이동
- 전역 데몬 종료 (`cfprefsd` `Finder` `ControlCenter` …) — 2026-07-18 사고
- 인자 없는 `cmux close-surface` — 2026-07-24 자기 세션 종료 사고
- `~/.ssh/*` `~/.aws/credentials` 덮어쓰기, 크리덴셜 외부 전송

**ask** — 정당할 수도 있는 것
- `git reset --hard` `clean -f` `push --force` `stash clear` `branch -D` `reflog expire`
- 빌드 산출물이 아닌 대상의 `rm`
- 패턴이 넓은 `pkill` / `killall`
- `DROP TABLE` / `TRUNCATE`
- 머신 크리덴셜 **읽기**

**통과** — 일상 작업
- `rm -rf node_modules .next dist build coverage __pycache__` 등 재생성되는 것
- `~/.claude/logs` `statsig` 등 재생성되는 하위 경로
- 프로젝트 `.env` 읽기·쓰기 (배포 경계는 `secret-scan.sh`가 이미 막는다)
- `git push` `git checkout -b` `git commit`, 포트 기준 kill

이건 **과속방지턱이지 샌드박스가 아니다.** `xargs rm`처럼 한 겹 감싸면 빠져나간다.
강한 경계가 필요하면 `permissions.deny`를 쓴다.

## 스위치

| 환경변수 | 효과 |
|---|---|
| `QUALITY_GATE_DISABLE=1` | 편집 시점 검사 끄기 |
| `QUALITY_GATE_FORMAT=always` | 설정 없는 프로젝트에서도 포맷 강제 |
| `DANGER_GUARD_DISABLE=1` | 위험 명령 가드 끄기 |
| `CLAUDE_UNATTENDED=1` | **무인 세션용.** 차단하지 않고 로그만 남긴다 |
| `SESSION_GATE_DISABLE=1` | Stop 게이트 끄기 |
| `SESSION_GATE_MODE=block` | Stop 게이트를 **차단 모드**로 (2주 관찰 후 전환용) |

`CLAUDE_UNATTENDED`가 자동 판별이 아니라 명시적 마커인 이유: `permission_mode`도
`CLAUDE_CODE_ENTRYPOINT`도 대화형과 `-p` 모드를 구분하지 못한다(실측 — 둘 다 각각
`bypassPermissions` / `cli`로 동일). 잘못된 휴리스틱은 대화형 세션의 방어를 무력화한다.

## 로그

```
~/.claude/logs/quality-gate.log          # 차단한 편집
~/.claude/logs/danger-guard.log          # deny/ask 판정, 무인 통과 기록
~/.claude/logs/session-quality-gate.log  # would_block 카운터 ← 2주 뒤 판단 근거
```

## 2주 뒤 할 일 (2026-08-12경)

```bash
grep -c would_block ~/.claude/logs/session-quality-gate.log   # 몇 번 차단했을 것인가
grep would_block ~/.claude/logs/session-quality-gate.log | tail -20
```

빈도가 낮고 내용이 타당하면 `SESSION_GATE_MODE=block`으로 전환한다.
잦거나 오탐이 섞여 있으면 관찰 모드를 유지하거나 룰셋을 좁힌다.

## 성능

```bash
python3 ~/.claude/scripts/hook-profile.py            # 전체
python3 ~/.claude/scripts/hook-profile.py --event PreToolUse
```

같은 이벤트의 훅은 병렬 실행되므로 실제 벽시계는 합계가 아니라 max에 가깝다.
`PreToolUse matcher "*"`의 비용만은 **모든 툴콜**에 곱해지므로 특별히 주의한다.

도입 과정에서 함께 고친 것: 모든 python 훅이 pyenv shim(`python3`)을 거치고 있었다.
실측 **80ms → 10ms**(실 인터프리터). `~/.claude/bin/py` 심볼릭 링크 + exec form으로 바꿨다.
exec form은 셸을 거치지 않아 커맨드 인젝션과 프로필 오염(zshrc echo가 stdout JSON을 깨뜨리는 문제)도
동시에 막는다. pyenv 버전을 바꾸면 이 링크를 다시 걸어야 한다:

```bash
ln -sf ~/.pyenv/versions/<새버전>/bin/python3 ~/.claude/bin/py
python3 ~/.claude/scripts/hook-profile.py   # 훅이 조용히 죽지 않았는지 확인
```

## settings.json을 고칠 때

trailing comma 하나로 훅 24개 + permissions + env가 **에러 없이 전부 무효화**된다.
`--debug`로도 경고가 안 난다. 반드시:

```bash
cp ~/.claude/settings.json ~/.claude/settings.json.bak-$(date +%Y%m%d_%H%M%S)
# 편집
jq empty ~/.claude/settings.json || cp <백업> ~/.claude/settings.json
```
