# 실전 사용 예시

## 예시 1: Instagram Reel 마케팅 분석

**사용자 요청**:
> "~/Downloads/reel.mp4 이거 마케팅 관점에서 분석해줘"

**Claude 행동**:
1. source: `~/Downloads/reel.mp4` (로컬 파일)
2. Task 판단: "마케팅 관점"·"분석" → `qa` (Pro 권장)
3. AskUserQuestion: 모델 선택 (Pro 권장 — qa는 thinking 필요)
4. AskUserQuestion: 저장 경로
5. 실행:
```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  ~/Downloads/reel.mp4 \
  --task qa --model pro \
  --output-dir ~/Downloads/gemini-video-analysis \
  --question "마케팅 관점에서 이 영상을 분석해줘. 메시지, 타겟, CTA 강도, 개선점."
```

## 예시 2: YouTube 영상 챕터 추출

**사용자 요청**:
> "https://youtube.com/watch?v=XXX 이거 챕터 나눠줘"

**Claude 행동**:
1. source: YouTube URL
2. Task: "챕터 나눠줘" → `chapters` (Flash 권장)
3. AskUserQuestion: 모델 (Flash 권장)
4. AskUserQuestion: 저장 경로
5. 실행:
```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  "https://youtube.com/watch?v=XXX" \
  --task chapters --model flash \
  --output-dir ~/Downloads/gemini-video-analysis
```

## 예시 3: 긴 영상의 특정 구간만

**사용자 요청**:
> "이 영상의 5분~7분 구간만 봐줘: https://..."

**Claude 행동**:
1. Task: `clip`
2. `--start 300s --end 420s`
3. 실행:
```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  "https://..." \
  --task clip --model flash \
  --start 300s --end 420s
```

## 예시 4: 구조화된 JSON으로

**사용자 요청**:
> "이 릴스를 JSON으로 정형화해서 추출해줘. DB에 넣을 거야"

**Claude 행동**:
1. Task: `structured` (Pro 권장 — 정확성)
2. 실행:
```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  /path/to/reel.mp4 \
  --task structured --model pro
```

## 예시 5: 자유 질문 (QA + thinking)

**사용자 요청**:
> "이 광고에서 시청자가 놓치기 쉬운 결정적 약점이 뭘까?"

**Claude 행동**:
1. Task: `qa` (Pro 필수 — thinking)
2. `--question`에 질문 그대로 전달
3. 실행:
```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  "<URL or 경로>" \
  --task qa --model pro \
  --question "이 광고에서 시청자가 놓치기 쉬운 결정적 약점이 뭘까?"
```

## 예시 6: 빠른 액션 정밀 분석

**사용자 요청**:
> "이 영상에 빠르게 지나가는 텍스트랑 가격표 다 찾아줘"

**Claude 행동**:
1. Task: `high-fps`
2. `--fps 5` 권장 + 비용 5-10배 증가 사전 고지
3. 실행:
```bash
python3 ~/.claude/skills/gemini-video-analysis/scripts/analyze.py \
  /path/to/ad.mp4 \
  --task high-fps --model pro --fps 5
```

## 안티 패턴 (피해야 할 사용)

### ❌ 너무 긴 영상 (1시간+) → Flash-Lite 사용
Flash-Lite는 thinking 미지원이라 깊은 분석 불가. 긴 영상은 Pro + clip 분할 권장.

### ❌ qa task에 Flash-Lite
thinking 미지원 → 깊이 떨어짐. Pro 또는 Flash 사용.

### ❌ 사용자가 모델 명시했는데 무시
사용자가 "Pro로 해줘" 했으면 AskUserQuestion 건너뛰고 바로 진행.

### ❌ private/unlisted YouTube URL
거부됨. 사용자에게 public 영상으로 바꾸도록 안내.
