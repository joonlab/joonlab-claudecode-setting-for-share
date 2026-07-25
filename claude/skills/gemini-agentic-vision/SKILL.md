---
name: gemini-agentic-vision
description: |
  Gemini API(gemini-3-flash-preview)를 활용한 이미지 분석 + 자율 코드 실행 스킬.
  이 스킬은 사용자가 (1) 이미지 파일 경로와 함께 분석, 크롭, 변환, 데이터 추출, 객체 감지 등을 요청하거나,
  (2) "이미지 분석", "사진에서 ~해줘", "이미지 처리", "gemini vision", "비전 에이전트" 등을 언급하거나,
  (3) Claude의 기본 멀티모달로는 부족한 고정밀 이미지 처리가 필요할 때 활성화된다.
  Gemini의 Vision + Thinking + Code Execution 3가지 능력을 조합하여
  이미지를 보고 자율적으로 사고→코드 작성→실행→결과 반환 루프를 수행한다.
version: 0.1.0
---

# Gemini Agentic Vision

Gemini API의 Vision + Extended Thinking + Code Execution을 조합하여,
이미지를 입력받고 자율적으로 분석→코드 작성→실행→결과물 생성을 수행하는 스킬.

## 환경 요구사항

- Python 패키지: `google-genai` (설치됨)
- API 키: `GEMINI_PAID_API_KEY` 환경변수 (`.zshrc`에 설정됨)
- 모델: `gemini-3-flash-preview`

## 사용법

### 기본 실행

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "<이미지_경로>" \
  "<프롬프트>"
```

### 출력 디렉토리 지정

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "<이미지_경로>" \
  "<프롬프트>" \
  --output-dir "<출력_디렉토리>"
```

### 생성된 코드 저장

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "<이미지_경로>" \
  "<프롬프트>" \
  --save-code "/tmp/generated.py"
```

### JSON 결과 출력 (파싱용)

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "<이미지_경로>" \
  "<프롬프트>" \
  --json
```

**중요**: 반드시 `source ~/.zshrc &&`를 앞에 붙여 `GEMINI_PAID_API_KEY` 환경변수를 로드한다.

## 워크플로우

### Phase 1: 프롬프트 구성

사용자의 요청을 Gemini에 최적화된 프롬프트로 변환한다:

| 사용자 요청 | 최적 프롬프트 |
|---|---|
| "동물만 잘라내줘" | "Detect all animals, crop each one, and save as separate images" |
| "데이터 추출해줘" | "Extract all data from this chart and output as CSV" |
| "빨간 박스로 표시해줘" | "Draw red bounding boxes around all buttons and save the annotated image" |
| "개수 세줘" | "Count all items, number each one on the image, and report total" |
| "비교해줘" | "Analyze this image and describe key visual elements in detail" |

프롬프트는 **영어로 작성**하면 Gemini의 코드 실행 정확도가 높아진다.

### Phase 2: 스크립트 실행

`scripts/gemini_vision.py`를 Bash로 실행한다. 스크립트가 자동으로:
1. 이미지를 base64로 인코딩하여 Gemini API에 전달
2. Gemini가 이미지를 분석하고 사고 과정(Thinking)을 노출
3. 필요시 Python 코드를 자율 생성하고 서버에서 실행
4. 실행 결과(텍스트, 이미지, 데이터)를 반환

### Phase 3: 결과 확인

스크립트 출력에서:
- `🖼️ [Output Image]` 뒤의 경로 → 생성된 이미지 파일
- `📝` 뒤의 텍스트 → Gemini의 분석 결과
- `💻 [Code]` → 실행된 코드 (참고/재사용 가능)
- `✅ [Result]` → 코드 실행 출력

출력된 이미지 파일은 Read 도구로 사용자에게 보여준다.

### Phase 4: 후속 처리

Gemini 결과를 바탕으로 추가 작업이 필요하면:
- 생성된 코드를 로컬에서 수정·재실행
- 출력 이미지를 추가 가공
- 추출된 데이터를 다른 형식으로 변환

## 예시

### 이미지에서 객체 크롭

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "/path/to/photo.jpg" \
  "Detect and crop all animals in this image, save each as a separate file" \
  --output-dir "/path/to/output"
```

### 차트 데이터 추출

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "/path/to/chart.png" \
  "Extract all data from this bar chart and output as a CSV table" \
  --json
```

### UI 주석 달기

```bash
source ~/.zshrc && python3 ~/.claude/skills/gemini-agentic-vision/scripts/gemini_vision.py \
  "/path/to/screenshot.png" \
  "Draw red bounding boxes around all interactive elements (buttons, inputs, links) and label each one"
```

## Gemini의 핵심 능력

이 스킬이 활용하는 Gemini의 3가지 조합:

1. **Vision** — 이미지를 `inlineData`로 전달하여 시각적 분석
2. **Thinking** — `includeThoughts: true`로 사고 과정 노출 (분석 전략, 코드 계획)
3. **Code Execution** — `codeExecution` 도구로 Python 코드를 서버에서 자율 실행

이 조합으로 Gemini가 자율적으로 관찰→사고→코드작성→실행→결과확인 사이클을 수행한다.
