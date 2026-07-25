# Prompt Contract — 11-slot Stack

복잡한 비주얼(포스터, 썸네일, 광고, 인포그래픽, 슬라이드, 제품 상세, UI mockup, 텍스트 포함 이미지 등)에 사용할 **구조화된 프롬프트 템플릿**.

배경: prompt-subtraction 실험(60 변형 × 6 템플릿 × 10 제거 단계)에서, 다음 slot들을 빼면 결과가 통제 불능 상태가 됨이 검증됨 — `Output`, `Constraints`, `Text rules`, `Layout`, `Light/material/color`, `Composition`. 따라서 **상업/시네마틱/UI/텍스트 헤비 작업에서는 11개 slot 전부 채우기를 권장**.

## 11-slot 템플릿

```text
[Purpose] 결과물의 용도 (광고/UI mock/인포그래픽/포스터 등)
[Core brief] 한 문장으로 요약했을 때도 의미가 통하는 핵심
[Required elements] 반드시 들어가야 할 객체/사람/소품/시각 요소
[Context / environment] 시간, 장소, 시대, 세계관, 상황
[Style / rendering] 사진/에디토리얼/필름 스틸/3D/일러스트/UI/제품 광고 등
[Composition / framing] crop, 카메라 앵글, 피사체 위치, 거리, aspect
[Light / material / color] 광원, 반사, 텍스처, 팔레트
[Layout / spatial relationships] 전경/후경, 네거티브 스페이스, 텍스트 배치 영역
[Text rules] 정확한 카피, 위치, 폰트 스타일 또는 "no text"
[Constraints / bans / fixed details] no watermark, no logo, identity 유지, 추가 인물 금지 등
[Output] aspect ratio, 해상도 의도, 포맷, quality 레벨
```

## 빠른 초안용 (slot 3개)

긴급/탐색 단계에서는:

```text
[Subject] + [Context / environment] + [Style / medium]
```

만족스러우면 그 다음 generate 전에 composition/lighting/text/constraints/output을 추가.

## 카테고리별 슬롯 우선순위

| 카테고리 | 핵심 slot |
|----------|-----------|
| Photography / portrait | Camera/film/lens, lighting, texture, identity, wardrobe, pose, gaze, background, output |
| Cinematic still | 35mm/16mm 필름 스틸, lens + DoF, motivated lighting, action, environment, palette, foreground/background, film stock, tone |
| Text rendering | 정확한 텍스트(따옴표 + ALL CAPS), placement, hierarchy, font 캐릭터, 표면 통합 (curvature/perspective), `no extra text` |
| Product / ad | product identity, surface/material, hero angle, lighting, shadow/reflection, 보조 소품, 카피 공간(whitespace), brand-safe constraints |
| Character concept | role, silhouette, costume layers, props, pose, world context, material palette, expression, framing, anatomy/identity constraints |

## 공식 Cookbook 튜닝 규칙

- 프롬프트는 **안정된 순서**로 배치하고 의도(광고/UI/포스터/편집)를 명시
- 복잡한 production 프롬프트는 **labeled section / 짧은 줄**로 분리, 한 단락에 몰아넣지 말 것
- 포토리얼리즘은 `photorealistic`을 명시 + 실제 텍스처/일상적 결함 (모공, 주름, 먼지) 추가
- 카메라/렌즈 용어는 **look/framing 큐**이지 물리적 보장이 아님
- 지연 민감/대량 작업은 `quality: "low"`로 시작, 마지막에 medium/high로 승격
- 정밀 편집은 `change only X` + `keep everything else the same` + 매 이터레이션마다 preserve 리스트 반복
- 다중 이미지 입력은 `Image 1`, `Image 2`로 라벨링하고 어느 이미지가 subject/style/setting/lighting/pose를 제공하는지 명시
- 이터레이션은 **single-change follow-up**이 누적 단일 프롬프트보다 효과적

## Iteration by Subtraction (재시도 진단)

결과가 의도와 다를 때 **어느 slot이 부족했는지 매핑하고 그 slot만 보강**:

| 증상 | 보강할 slot |
|------|-------------|
| crop이 잘못됨 | `[Composition / framing]` + `[Output]` |
| 객체가 빠짐 | `[Required elements]` |
| 텍스트가 깨짐/오타 | `[Text rules]` (정확한 텍스트 따옴표, 폰트 character, surface integration) |
| 레이아웃이 혼란 | `[Layout / spatial relationships]` |
| 분위기가 어긋남 | `[Light / material / color]` + `[Context]` |
| "AI tip" 일반적 느낌 | `[Style / rendering]` (캡처 디테일) + anti-slop constraints |
| identity drift (편집) | `[Constraints]`에 preserve 리스트 강화 |
| watermark/logo 등장 | `[Constraints]`에 `no watermark, no logo` 명시 |

> 핵심: **새로운 일반 형용사를 더하지 말고**, 빠진 slot을 정확히 찾아서 보강할 것.

## 출처

- 공식 OpenAI Cookbook (image generation prompting)
- 사용자 prompt-subtraction 실험 (60 variants × 6 templates × 10 stages)
- `gpt-image-2` 공식 모델 가이드 (2026-04-21 snapshot)
