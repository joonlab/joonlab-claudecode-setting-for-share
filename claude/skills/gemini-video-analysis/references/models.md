# 모델 가이드

## Gemini 3 계열 영상 분석 모델 비교

| 모델 ID | Alias | Input ($/1M) | Output ($/1M) | thinking | 추천 task |
|---------|-------|-------------:|--------------:|----------|-----------|
| `gemini-3.1-pro-preview` | `pro` | 2.00 | 12.00 | ✅ 강함 | qa, structured, marketing 인사이트, 복잡한 추론 |
| `gemini-3-flash-preview` | `flash` | 0.50 | 3.00 | ✅ 중간 | summary, chapters, 일반 분석 (기본 추천) |
| `gemini-3.1-flash-lite-preview` | `flash-lite`, `lite` | 0.25 | 1.50 | ❌ 미지원 | 단순 요약, 대량 처리, Reel/Shorts |

> Pro의 prompt가 200k 토큰을 초과하면 단가가 input $4.00 / output $18.00로 인상됩니다. 영상 길이가 매우 긴 경우만 해당.

## 모델 선택 가이드 (실무)

### 영상 길이 기준
- **30초 이하 (Reel/Shorts)** — Flash-Lite로도 충분. 비용 1원 안팎.
- **30초 ~ 5분** — Flash 권장. summary/chapters에 적합.
- **5분 ~ 30분** — Flash 또는 Pro. 추론·인사이트가 필요하면 Pro.
- **30분 이상** — Pro 또는 Flash + context caching 활용.

### 분석 목적 기준
| 목적 | 권장 모델 |
|------|----------|
| "뭐 하는 영상이야?" 단순 요약 | Flash-Lite |
| "챕터 나눠줘" 타임스탬프 추출 | Flash |
| "이 영상에서 X 찾아줘" 정보 추출 | Flash |
| "마케팅 관점에서 분석" 인사이트 | Pro |
| "왜 이렇게 만들었을까?" 추론 | Pro (thinking 강함) |
| "JSON으로 정형화" 구조화 | Pro 또는 Flash |
| "빠른 액션 자세히" 정밀 분석 | Pro + high-fps |

### 비용 직관 (환율 1,500원/USD)
- **8초 Reel 1회**: Pro 29원 / Flash 5원 / Flash-Lite **1원**
- **~2분 YouTube 1회**: Pro ~66원 / Flash ~17원 / Flash-Lite ~5원
- **30분 영상 1회**: Pro ~800원 / Flash ~200원 / Flash-Lite ~70원
- **Reel 1만 개 배치**: Flash-Lite ≈ 1만 원, Pro ≈ 30만 원

### 속도 직관 (실측)
| 영상 길이 | Pro | Flash | Flash-Lite |
|----------|----:|------:|----------:|
| 8초 Reel | ~15s | ~6s | **~2s** |
| ~2분 YouTube | ~16s | ~9s | **~4s** |

## 사용 시 주의

### Gemini 3 Pro Preview (구버전) — 절대 사용 금지
- `gemini-3-pro-preview`는 **2026-03-09에 deprecated**.
- 반드시 `gemini-3.1-pro-preview`로 마이그레이션.

### Flash-Lite의 thinking 미지원
- `thoughts_token_count`가 `None`을 반환 → 코드에서 0으로 정규화 처리 필요.
- 깊은 추론이 필요한 task(qa)에는 비추천.

### 토큰 계산 공식 (대략)
- 1 FPS, default resolution: **~300 토큰/초**
- 1 FPS, low resolution: ~100 토큰/초
- 5 FPS, default: ~1,450 토큰/초 (frame 5배, audio 그대로)
- + 프롬프트 토큰 + 메타데이터 약간

영상 길이로 prompt 토큰 추정: `prompt ≈ 300 × duration_sec + 1000`
