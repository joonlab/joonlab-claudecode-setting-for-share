---
name: agent-log
description: >
  에이전트 실행 결과를 프로젝트의 logs/ 폴더에 '표준 7항목' 형식으로 1줄 기록한다.
  다음 상황에서 사용하라: 사용자가 "로그 남겨", "로그 기록해", "logs에 남겨줘"라고 하거나,
  에이전트가 입력·판단·실행·예외 중 한 단계를 마쳐서 운영 기록을 남겨야 할 때.
  하네스 규칙 "로그 없는 호출 = 안 한 것"(CLAUDE.md §5)을 이 스킬이 형식으로 강제한다.
---

# agent-log — 표준 로그 1줄 남기기

## 표준 7항목 (파이프 `|` 구분)

```
timestamp | agent | step | input_summary | output_summary | status | human_review
```

| 항목 | 의미 | 예시 |
|---|---|---|
| `timestamp` | ISO 8601 (초까지) | `2026-07-24T10:11:52` |
| `agent` | 어떤 에이전트인가 | `researcher_agent` |
| `step` | 4단계 중 하나 | `입력` / `판단` / `실행` / `예외` |
| `input_summary` | 무엇을 받았나 (짧게) | `web_search(카페 마케팅 동향)` |
| `output_summary` | 무엇을 냈나 (짧게) | `summary_len=420` |
| `status` | 결과 | `success` / `fail` / `pending` / `held` |
| `human_review` | 사람 확인 필요? | `none` / `대표` / `대표확인대기` |

## 어떻게 기록하나

1. 기록 파일: **`logs/run.log`** (없으면 만든다). 날짜별로 나누고 싶으면 `logs/<YYYY-MM-DD>.log`.
2. 위 7항목을 ` | ` 로 이어 **한 줄**로 만든다.
3. 파일 **끝에 append** 한다 (기존 줄을 절대 덮어쓰지 않는다).

### 실행 예 (셸)
```bash
echo "2026-07-24T10:11:52 | researcher_agent | 실행 | web_search(카페 마케팅 동향) | summary_len=420 | success | none" >> logs/run.log
```

> timestamp 는 실제 현재 시각으로 채운다. 파일이 없으면 첫 줄에 헤더 주석을 남겨도 좋다:
> `# timestamp | agent | step | input_summary | output_summary | status | human_review`

## 규칙

- **성공도 실패도 남긴다.** status=fail 이면 사용자(대표)에게도 한 줄로 알린다.
- input/output 은 요약만 (민감정보·개인정보 원문은 로그에 넣지 않는다).
- 로그를 남기지 않고 끝나는 실행 경로를 만들지 않는다.
