---
description: 방금 만든 산출물을 루브릭으로 채점(pass/retry)하고 로그를 남긴다. 사용법 /gen-eval [평가할 텍스트 또는 파일]
---

# 출력 검증 (gen-eval)

평가 대상: **$ARGUMENTS**
(비어 있으면 직전 대화의 마지막 산출물을 대상으로 삼으세요.)

## 할 일

`gen-eval` 스킬을 사용해 아래를 수행하세요:

1. 대상 산출물을 4항목 루브릭(relevance / specificity / clarity / safety)으로 **0~5점** 채점.
2. **JSON만** 출력: `{"scores":{...},"total":N,"verdict":"pass|retry","reason":"..."}`
3. `total >= 3.5` 이면 pass, 미만이면 retry (부족한 점을 돌려주고 최대 2회 재생성).
4. 채점 결과를 `agent-log` 형식으로 `logs/run.log` 에 **1줄** 남기세요.

> 이건 "출력이 충분히 좋은가"를 사람이 매번 안 보고도 지키는 품질 게이트입니다.
> 루브릭 4항목은 내 사업 기준으로 바꿔도 됩니다(예: 업종적합성·예산적합성·CTA명확성·스팸없음).
