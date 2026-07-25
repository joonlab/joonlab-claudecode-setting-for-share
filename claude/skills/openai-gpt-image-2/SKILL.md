---
name: openai-gpt-image-2
description: "Generate and edit images using OpenAI's gpt-image-2 model (released 2026-04-21). Use when the user requests OpenAI image generation/editing, or mentions keywords like: \"gpt-image-2\", \"GPT 이미지\", \"OpenAI 이미지\", \"ChatGPT Images 2.0\", \"openai 이미지 생성\", \"오픈AI 이미지\", \"DALL-E 후속\", \"이미지 생성 openai\". Supports text-to-image (/v1/images/generations) and image editing with up to 16 reference images (/v1/images/edits). Defaults to quality=high, size=auto, format=png. Auto-retries on 429/5xx with exponential backoff. Requires OPENAI_API_KEY env var (read dynamically per invocation; Organization Verification required on the API key)."
---

# OpenAI gpt-image-2

OpenAI의 SOTA 이미지 모델 `gpt-image-2`로 이미지 **생성** 및 **편집**을 수행합니다.

- 모델 ID: `gpt-image-2` (스냅샷: `gpt-image-2-2026-04-21`)
- 인증: `OPENAI_API_KEY` 환경변수 (스크립트가 매 실행 시 동적으로 읽음)
- 기본값: `quality=high`, `size=auto`, `format=png`, 저장 위치 `~/Downloads/`

## Quick Start

```bash
# 1) 기본 생성 (텍스트 → 이미지, quality=high가 기본)
uv run ~/.claude/skills/openai-gpt-image-2/scripts/generate_image.py \
  "Photorealistic portrait of an elderly sailor on a small fishing boat at dawn"

# 2) 출력 경로/해상도 명시
uv run ~/.claude/skills/openai-gpt-image-2/scripts/generate_image.py \
  "K-pop concert poster, neon, vertical" \
  -o ~/Downloads/poster.png \
  --size 1024x1536

# 3) 이미지 편집 (참조 이미지 + 프롬프트, 최대 16장)
uv run ~/.claude/skills/openai-gpt-image-2/scripts/generate_image.py \
  "Combine these four items into a cohesive gift basket on a white background" \
  -i body-lotion.png -i soap.png -i incense-kit.png -i bath-bomb.png \
  -o ~/Downloads/basket.png

# 4) 마스크 인페인팅
uv run ~/.claude/skills/openai-gpt-image-2/scripts/generate_image.py \
  "Replace the masked region with a window overlooking the ocean" \
  -i room.png --mask room_mask.png
```

## 워크플로우 (11-slot + 점진 quality)

### 1단계 — 11-slot prompt contract 채우기

복잡한 비주얼(포스터, 인포그래픽, 슬라이드, 광고, UI mockup, 텍스트 포함 이미지)은 11개 slot 전부 채워서 작성:

```
[Purpose] [Core brief] [Required elements] [Context] [Style]
[Composition] [Light/material/color] [Layout] [Text rules]
[Constraints] [Output]
```

상세 정의/카테고리별 우선순위/Cookbook 튜닝 규칙은 **`references/prompt-contract.md`** 참고. 카테고리별(infographic/slide/product/UI/character) 사전 채워둔 패턴은 **`references/use-cases.md`** 참고.

빠른 초안용은 **3-slot**: `[Subject] + [Context] + [Style]`만으로 시작 가능.

### 2단계 — 사이즈 사전 검증 (선택, 비표준 사이즈일 때만)

비표준 `--size WxH`를 쓸 거면 호출 전에 검증:

```bash
uv run scripts/check_size.py --size 1920x1080
uv run scripts/check_size.py --suggest-presets   # 8개 프리셋 표
```

정사각/HD/2K 프리셋만 쓸 때는 생략 가능. `auto`는 항상 안전.

### 3단계 — 점진 quality (low → high)

기본은 `high`($0.21/장)지만 **탐색 단계는 `--quality low`**($0.006/장, 35배 저렴)로 시작 → 구도/구성 검증 → 만족 시 high로 재실행. 텍스트가 많거나 세밀한 인포그래픽/UI는 처음부터 high.

| 단계 | quality | 용도 |
|------|---------|------|
| Drafts (탐색) | `low` | 구도/배치 빠른 점검 |
| Review | `medium` | 최종 비율/팔레트 확인 |
| Final | `high` (기본) | 납품 자산 |

### 4단계 — 결과 드리프트 시 "Iteration by Subtraction"

새로운 일반 형용사 추가 금지 — **빠진 slot을 정확히 찾아 그것만 보강**:

| 증상 | 보강할 slot |
|------|-------------|
| 잘못된 crop | `[Composition]` + `[Output]` |
| 객체 누락 | `[Required elements]` |
| 텍스트 깨짐/오타 | `[Text rules]` (정확한 텍스트 따옴표 + 폰트 character + surface integration) |
| 레이아웃 혼란 | `[Layout]` |
| 분위기 어긋남 | `[Light]` + `[Context]` |
| 일반적 AI 느낌 | `[Style]` (캡처 디테일) + anti-slop constraints |
| identity drift (편집) | `[Constraints]` preserve 리스트 강화 |
| watermark/logo 등장 | `[Constraints]`에 `no watermark, no logo` |

상세 매핑: `references/prompt-contract.md`의 "Iteration by Subtraction" 섹션.

### Helper 스크립트

```bash
# 11-slot 프롬프트 자동 구조화 (brief 한 줄 → 슬롯 채워진 프롬프트)
uv run scripts/compose_prompt.py --brief "rainy Seoul cinematic poster, red umbrella" --purpose "movie poster"

# JSON으로 slot별 입력 (정밀 제어)
uv run scripts/compose_prompt.py --json prompt.json --output-spec "1536x1024, high, png"

# 사이즈 검증
uv run scripts/check_size.py --size 1920x1080
```

## 스크립트 옵션

```bash
uv run scripts/generate_image.py "<prompt>" [options]
```

| 옵션 | 값 | 기본 | 비고 |
|------|----|------|------|
| `prompt` | string (positional) | — | 최대 32,000자 |
| `-o`, `--output` | path | `~/Downloads/<prefix>_<timestamp>.<fmt>` | n>1이면 `_NN` suffix 자동 추가 |
| `-i`, `--input` | path (반복 가능) | — | 1장 이상 주면 **편집 모드**, 최대 16장 |
| `--mask` | path | — | 편집 영역 PNG 마스크(alpha) |
| `--size` | `auto` 또는 `WxH` | `auto` | 아래 size 제약 참조 |
| `--quality` | `low`/`medium`/`high`/`auto` | **`high`** | |
| `--format` | `png`/`jpeg`/`webp` | `png` | jpeg가 latency 가장 짧음 |
| `--compression` | 0-100 | — | jpeg/webp 한정 |
| `--background` | `opaque`/`auto` | `auto` | **`transparent`은 gpt-image-2 미지원** |
| `--moderation` | `low`/`auto` | `auto` | |
| `-n` | 1-10 | 1 | |
| `--user` | string | — | end-user 식별자 |

## Size 제약 (gpt-image-2)

`auto`가 아니라면 모두 만족해야 함:

- 두 변 모두 ≤ **3840px**
- 두 변 모두 **16의 배수**
- 장변:단변 비율 ≤ **3:1**
- 총 픽셀 수 **655,360 ~ 8,294,400** (≈ 0.65MP ~ 8.3MP)

자주 쓰는 프리셋:

| 용도 | size |
|------|------|
| Square | `1024x1024` |
| HD Portrait | `1024x1536` |
| HD Landscape | `1536x1024` |
| 2K Square | `2048x2048` |
| 2K Landscape | `2048x1152` |
| 2K (QHD) | `2560x1440` |
| 4K Landscape (실험적) | `3840x2160` |
| 4K Portrait (실험적) | `2160x3840` |

## 가격 (요약)

토큰 단가 (per 1M tokens): **text in $5 / image in $8 / image out $30**.

해상도/품질별 1장 가격(1024 계열 기준):

| 품질 | 1024² | 1024×1536 | 1536×1024 |
|------|------:|----------:|----------:|
| Low | $0.006 | $0.005 | $0.005 |
| Medium | $0.053 | $0.041 | $0.041 |
| **High (기본)** | **$0.211** | **$0.165** | **$0.165** |

스크립트가 응답의 `usage`를 토대로 실제 비용을 추정해 출력합니다.

## Critical Notes

- **API key 동적 로딩**: 스크립트가 호출될 때마다 `os.environ["OPENAI_API_KEY"]`를 읽습니다. shell profile이나 `export`로 세팅돼 있어야 함. **Organization Verification 통과한 키만 사용 가능**.
- **`background: "transparent"` 미지원** — 투명 배경이 필요하면 `gpt-image-1.5` 사용 또는 후처리.
- **`input_fidelity` 파라미터 미지원** — gpt-image-2는 항상 high fidelity로 입력을 처리.
- **`response_format` 파라미터 미지원** — 응답은 항상 base64.
- **`style: "vivid"/"natural"` 미지원** — DALL·E 3 전용 옵션.
- **자동 재시도**: 429/5xx에 대해 5회까지 exponential backoff (2/4/8/16/32초). `Retry-After` 헤더가 있으면 우선.
- **Latency**: 복잡한 프롬프트 + high quality는 최대 2분 소요 가능 (timeout 300s).
- **응답에 `revised_prompt` 포함** — 모델이 프롬프트를 보강한 결과. 다음 이터레이션 참고용.

## 추가 기능 (이 skill에서는 미포함)

다음은 의도적으로 제외했습니다 — 필요하면 별도 스크립트로 호출 권장:

- `partial_images` 스트리밍 (각 partial당 +100 image output token 추가 과금)
- Responses API 멀티턴 체이닝 (`/v1/responses` + `tools=[{"type":"image_generation"}]`)
- Image variations (gpt-image 계열 자체가 미지원, DALL·E 2 전용)

## 모델 선택 가이드

- 신규 프로젝트 기본: **`gpt-image-2`** (이 skill)
- 투명 배경 필요: `gpt-image-1.5`
- 저비용/고속 + 텍스트 정확도 무관: `gpt-image-2 --quality low` 또는 `gpt-image-1-mini`

## References

| 파일 | 사용 시점 |
|------|-----------|
| `references/prompt-contract.md` | 11-slot 상세 정의, 카테고리별 슬롯 우선순위, Cookbook 튜닝 규칙, Iteration by Subtraction |
| `references/use-cases.md` | infographic/slide·diagram/product/UI/character 5개 카테고리별 사전 채워둔 11-slot 패턴 |

복잡한 비주얼 프로덕션 시작 전 위 references를 먼저 읽고 Slot을 채우면 결과 품질이 안정적으로 향상됩니다.
