# Task별 프롬프트 가이드

각 task의 system prompt와 temperature는 `scripts/prompts.py:TASKS`에 정의되어 있습니다. 이 문서는 **왜 그렇게 설계했는지**와 **언제 어떤 task를 골라야 하는지**를 설명합니다.

## 공통 설계 원칙

모든 task에 `COMMON_SYSTEM` 지침이 prefix됩니다:
1. **시각 + 오디오 모두 활용** — 영상은 멀티모달, 한쪽만 쓰면 정보 손실
2. **MM:SS 형식 타임스탬프 강제** — 사후 처리 파이프라인에 일관성 필수
3. **추측은 명시** — hallucination 방지 (예: "추정", "~로 보임")
4. **한국어 답변, 고유명사 원어 유지** — 검색·기록 가능성
5. **출력 형식 정확 준수** — 다운스트림 자동화 가능
6. **사실 위주** — 영상에 없는 정보 추가 금지

## Task 매트릭스

| task | temperature | thinking | media_resolution | structured | 언제 쓸까? |
|------|------------:|---------:|------------------|------------|-----------|
| `summary` | 0.4 | 기본 | 기본 | – | "뭐야?" "요약해줘" |
| `chapters` | 0.2 | 기본 | 기본 | – | 타임스탬프·구간 필요할 때 |
| `structured` | 0.1 | 기본 | 기본 | ✅ | 후처리 파이프라인 입력 |
| `clip` | 0.3 | 기본 | 기본 | – | 긴 영상의 일부만 보고 싶을 때 |
| `qa` | 0.6 | **dynamic** | 기본 | – | "왜?" "어떻게?" 추론·통찰 |
| `high-fps` | 0.3 | 기본 | **HIGH** | – | 빠른 액션·작은 텍스트 |

### temperature 선택 근거
- **0.1 (structured)**: JSON 일관성 최우선. 같은 영상에 두 번 돌려도 같은 결과여야 다운스트림 안정.
- **0.2 (chapters)**: 타임스탬프는 정확해야. 창의성 거의 불필요.
- **0.3 (clip, high-fps)**: 사실 묘사 위주, 약간의 자연스러움.
- **0.4 (summary)**: 사실 + 가독성 있는 표현.
- **0.6 (qa)**: 추론·해석·통찰 허용. 다양한 관점 가능.

### thinking 사용 근거
- **기본 (None)**: 모델 디폴트. Pro/Flash는 자동으로 적당히 사용.
- **dynamic (-1)**: qa에서만. 복잡한 추론이 필요하니 모델이 알아서 충분히 thinking.
- **include_thoughts=True (qa)**: 사용자가 모델의 추론 과정을 보고 신뢰성 판단 가능.

## 각 task 상세

### summary
**출력 4섹션 강제**: 한 줄 요약 / 시각 요소 3 / 오디오 톤 / 타겟 청중.
- 시각/오디오/타겟을 명시적 분리 → "뭉뚱그린 요약" 방지
- 시각 요소에 타임스탬프 강제 → 검증 가능성

### chapters
**전체 길이 추정 → 챕터 → 하이라이트** 3단계.
- 챕터는 [start-end] 구간 명시 → 후속 편집·발췌에 사용 가능
- 하이라이트는 단일 시점 → "이 부분 봐야 함" 추출용

### structured
Pydantic `VideoAnalysis` 모델로 강제. 필드:
- `title_guess`, `one_line_summary`, `category` (enum 12종)
- `duration_estimate_seconds`
- `highlights[]` (timestamp, description, importance)
- `entities[]` (name, type, first_seen)
- `audio_summary`, `visual_summary`
- `suggested_tags[]`

후처리: DB 적재, 추천 시스템 피처, 콘텐츠 자동 태깅 등.

### clip
videoMetadata로 영상의 일부만 처리. 토큰·비용 절감.
- 시간 형식: `"60s"`, `"1m30s"`, `"1250s"` 등 (s suffix 필수)
- 긴 영상에서 "이 부분만 봐줘"

### qa
**근거 제시 필수**. 사용자가 던진 자유 질문에 대해:
- 표면적 사실 vs 의도 vs 함의 구분
- improvement suggestion 1-2개 자동 추가
- thoughts(추론 과정) 출력으로 신뢰성 검증

`--question "..."` 인자로 사용자 질문 직접 전달. 없으면 기본 "깊이 분석" 프롬프트.

### high-fps
- fps 5+ 권장 (1FPS 기본)
- media_resolution HIGH 자동 적용
- 토큰 5-10배 → 사전 고지 필요
- 빠른 광고 컷, 화면 전환, 작은 텍스트(가격표·로고) 정밀 인식용
