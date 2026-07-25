---
name: gemini-video-analysis
description: Gemini 3 비디오 이해 API를 사용한 영상 분석 전문 스킬. 사용자가 (1) YouTube URL이나 로컬 영상 파일(.mp4/.mov/.webm 등)을 주면서 분석/요약/이해/추출을 요청할 때, (2) "영상 분석", "비디오 분석", "영상 요약", "유튜브 분석", "릴스 분석", "쇼츠 분석", "video analysis", "video summary", "이 영상 뭐야", "이 영상에서 ~ 찾아줘" 같은 표현이 사용될 때, (3) 영상에서 챕터/하이라이트/타임스탬프 추출, 영상 내 객체·인물·텍스트 인식, 영상 기반 Q&A, 마케팅 인사이트 도출 등이 필요할 때 반드시 활성화한다. 적절한 모델(Pro/Flash/Flash-Lite)을 사용자와 함께 선택하고, 분석 의도에 최적화된 system prompt와 temperature를 자동 적용하며, 결과를 markdown으로 저장한다. URL뿐 아니라 로컬 파일도 File API로 처리한다.
---

# Gemini Video Analysis

Gemini 3 모델을 사용해 영상(YouTube URL · 로컬 mp4/mov/webm 등)을 분석하는 스킬. 단순 요약부터 구조화된 JSON 추출, 추론형 Q&A까지 분석 의도에 맞춰 최적화된 프롬프트·temperature·모델을 적용한다.

## 트리거 신호

다음 조건 중 하나라도 충족하면 이 스킬을 사용한다:

- 사용자가 **YouTube URL** (`youtube.com/watch`, `youtu.be/`) 또는 **로컬 영상 파일 경로**(`.mp4`, `.mov`, `.webm`, `.mkv`, `.avi`, `.3gp`, `.flv`, `.wmv`)를 주면서 분석·요약·이해·추출·번역·정리를 요청
- 명시 키워드: "영상 분석", "비디오 분석", "영상 요약", "릴스 분석", "쇼츠 분석", "유튜브 분석", "video analysis", "analyze this video"
- 영상 내 정보 추출 요청: "이 영상에서 ~ 찾아줘", "타임스탬프 알려줘", "챕터 나눠줘", "출연자가 누구야"
- 영상 기반 Q&A: "이 영상 보고 ~에 대해 알려줘", "이 영상의 메시지는?"

## 핵심 워크플로

영상 분석 요청이 들어오면 **반드시 아래 순서로 진행**한다:

### 1단계 — 영상 source 확인

- URL인지 로컬 파일 경로인지 판별 (`scripts/analyze.py`가 자동 처리하지만, 잘못된 경로 등은 미리 검증)
- 로컬 파일이면 존재·크기 확인 (`ls -la`)
- YouTube의 경우 public 영상인지 확인 (private/unlisted 불가)

### 2단계 — 분석 task 판별

사용자 요청에서 task를 추론한다. 모호하면 `summary`로 진행하되, 명시 단서가 있으면 우선한다:

| 신호 | task |
|------|------|
| "요약", "어떤 내용", "뭐야" | `summary` |
| "챕터", "타임스탬프", "구간 나눠", "하이라이트" | `chapters` |
| "JSON", "구조화", "데이터 추출", "스키마" | `structured` |
| "특정 구간", "X초~Y초", "처음 N분만" | `clip` (start/end 인자 필요) |
| "왜", "어떻게", "분석해", "마케팅 관점", "개선점", "타겟" | `qa` (thinking 켬) |
| "고화질로", "세밀하게", "빠른 액션 봐줘" | `high-fps` |

### 3단계 — 모델 선택 (AskUserQuestion 필수)

**항상** 사용자에게 어떤 모델을 쓸지 묻는다. 단, 1초~10초 안에 끝나는 명백한 작업이라도 묻는다 (정책). 질문 시 비용 추정치를 함께 제시:

영상 길이를 모르면 보수적으로 "~30초" 가정 (Reel/Shorts 기본), 명시되어 있으면 그 값으로 계산.
- 토큰 추정: `prompt ≈ 100 × duration_sec + 1000` (영상 토큰화 + 프롬프트), output 약 300, thinking은 Pro 1500 / Flash 800 / Lite 0
- 비용 계산은 `scripts/_common.py:estimate_cost()` 함수 그대로 사용

질문 예시 (영상이 ~30초 추정인 경우):
```
question: 어떤 Gemini 3 모델을 쓸까요?
header: Model
options:
  - 🏆 Pro (gemini-3.1-pro-preview) - 최고 품질, thinking 강함 (예상: ~$0.02 / ~30원)
  - ⚡ Flash (gemini-3-flash-preview) - 균형 잡힌 속도/품질 (예상: ~$0.003 / ~5원)
  - 🪶 Flash-Lite (gemini-3.1-flash-lite-preview) - 가장 빠르고 저렴 (예상: ~$0.0005 / ~1원)
```

structured/qa task는 Pro/Flash 권장, summary/chapters는 Flash 권장, 단순 분류는 Flash-Lite로도 충분하다는 힌트를 옵션 description에 포함.

### 4단계 — 저장 경로 확인 (AskUserQuestion 필수)

결과 markdown을 어디에 저장할지 묻는다. 표준 옵션:

```
question: 분석 결과를 어디에 저장할까요?
header: Save to
options:
  - ~/Downloads/gemini-video-analysis/ (기본 권장)
  - 현재 디렉터리 (./outputs/)
  - 직접 경로 입력
```

선택된 경로가 없으면 생성한다. 파일명은 `{YYYYMMDD_HHMMSS}_{task}_{model_short}.md`.

### 5단계 — 실행

`scripts/analyze.py`를 호출한다. 인자 규칙:

```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  <source> \
  --task <summary|chapters|structured|clip|qa|high-fps> \
  --model <pro|flash|flash-lite> \
  --output-dir <save_path> \
  [--start 60s --end 180s] \    # clip task일 때
  [--fps 5 --resolution high]   # high-fps task일 때
```

스크립트는:
- Source가 로컬이면 File API 업로드 후 ACTIVE 대기
- task별 최적 system instruction · temperature · response_schema 적용 (`references/prompts.md` 참조)
- 응답을 markdown으로 저장하고 토큰/비용을 함께 기록
- stdout에 핵심 결과 + 비용 출력

### 6단계 — 사용자 보고

실행이 끝나면 다음 형태로 보고한다:

```
## 📊 분석 결과 요약

**영상**: {source 요약}
**모델**: {model_id}
**Task**: {task}
**소요 시간**: {elapsed}s
**비용**: ${usd} (≈ {krw}원)

### 핵심 응답
{응답의 핵심 1-3 포인트}

저장 위치: {파일 경로}
```

## 분석 task별 세부 가이드

### `summary` — 기본 요약 (기본값)
- temperature: 0.4
- 시각/오디오 모두 활용
- 한 줄 요약 + 시각 요소 + 오디오 톤 + 타겟 청중 4섹션 출력

### `chapters` — 챕터/하이라이트
- temperature: 0.2 (타임스탬프 정확성 우선)
- MM:SS 형식 필수
- 챕터별 1-2문장 요약 + 핵심 하이라이트 3-5개

### `structured` — Pydantic 스키마 기반 JSON
- temperature: 0.1
- `response_mime_type: application/json` + `response_schema`
- 후처리 파이프라인 입력으로 사용 가능

### `clip` — 특정 구간만
- `videoMetadata.start_offset` + `end_offset` 사용
- 긴 영상에서 일부만 분석 (토큰 절감)
- 단위: "60s", "1m30s" 등

### `qa` — 추론형 Q&A
- temperature: 0.6
- `thinking_config.include_thoughts=True` 활성화
- Pro 권장 (Flash-Lite는 thinking 미지원)
- 사용자가 던진 질문을 그대로 user prompt로

### `high-fps` — 세밀한 디테일
- inline 전송 (20MB 미만), `videoMetadata.fps=5`
- `media_resolution=MEDIA_RESOLUTION_HIGH`
- 빠른 액션, 작은 텍스트, 미세한 표정 변화 분석용
- 토큰 비용 5-10배 증가 — 사용자에게 사전 고지

## 모델 가이드 빠른 참조

| 모델 ID | 단가 (Input/Output per 1M) | thinking | 추천 task |
|---------|---------------------------|----------|-----------|
| `gemini-3.1-pro-preview` | $2 / $12 | ✅ 강함 | qa, structured, marketing |
| `gemini-3-flash-preview` | $0.50 / $3 | ✅ 중간 | summary, chapters (기본) |
| `gemini-3.1-flash-lite-preview` | $0.25 / $1.50 | ❌ 미지원 | 단순 요약, 대량 처리 |

세부 가격·비교는 `references/models.md` 참조.

## 환경 요구사항

- 환경변수: `GEMINI_PAID_API_KEY` (유료 키 전용 — 이 변수만 사용)
- Python 패키지: `google-genai>=1.74.0`, `pydantic>=2.0` (이미 설치되어 있을 가능성 큼)

미설치 시:
```bash
pip install -r ~/.claude/skills/gemini-video-analysis/scripts/requirements.txt
```

## 참조 파일

분석 task가 모호하거나 더 정교한 프롬프트가 필요하면:
- `references/prompts.md` — 각 task별 system prompt 전체 텍스트 + temperature 권장값
- `references/models.md` — 모델별 가격·강점·약점 비교
- `references/examples.md` — 실제 사용 예시 5가지

## 주의사항

- **Gemini 3 Pro Preview**(`gemini-3-pro-preview`)는 2026-03-09 deprecated. 절대 사용 금지. 대신 `gemini-3.1-pro-preview` 사용.
- YouTube URL은 **public 영상만** 분석 가능 (private/unlisted 거부됨)
- File API 업로드 파일은 **48시간 자동 삭제** — 장기 보관 불가
- 무료 티어는 하루 YouTube 8시간 한도
- High FPS·High Resolution은 토큰 5-10배 → 사용자에게 사전 고지
- thinking이 켜진 모델은 output_tokens에 thinking이 포함되어 청구됨
