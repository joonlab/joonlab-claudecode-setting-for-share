# Use-case Playbook

특정 deliverable이 명시된 요청에 사용할 **카테고리별 압축 패턴**. 사용자 워크플로우(강의 자료, 콘텐츠 제작, 제품 홍보, AI 교육)에 자주 쓰는 5개로 한정.

각 패턴은 11-slot stack을 그 카테고리에 맞게 **사전 채워둔 가이드**.
전체 slot 정의는 `prompt-contract.md` 참고.

---

## 1. Infographic (정보 시각화)

```text
[Purpose] 인포그래픽 — 5단계 스킨케어 루틴을 처음 고객에게 전달
[Required elements] 5개 모듈 (헤더 + 본문 + 아이콘), 단계 번호, 화살표/플로우
[Context] 깨끗한 화이트 배경, 디지털 가이드용
[Style] 평면(flat) 일러스트, 두꺼운 라인, 미니멀
[Layout] 5개 모듈을 2:1 비율 가로 배치, 각 모듈 균등 간격, 읽기 순서 좌→우
[Text rules] 단계 제목(굵은 sans-serif) + 본문 12-15단어 (얇은 sans-serif), 정확한 텍스트는 사용자 입력에서, "no extra text"
[Constraints] no watermark, no logo, no decorative clutter, 정보 위계 명확
[Output] 1536×1024 PNG, quality high (텍스트 밀도 높음)
```

핵심 포인트:
- **텍스트 밀도가 높으면 quality high 필수** (low/medium은 글자 깨짐)
- 모듈 개수, 화살표 방향, 아이콘 스타일을 명시
- "decorative clutter 금지" 제약을 매번 추가

---

## 2. Slide / Diagram / Chart (강의/발표 자료)

```text
[Purpose] 강의 슬라이드 — RAG 아키텍처 다이어그램
[Required elements] 입력(query) → retriever → vector DB → LLM → output 5개 노드, 화살표 흐름, 각 노드 라벨
[Context] 화이트 배경, 16:9 슬라이드
[Style] 미니멀 다이어그램, isometric 또는 flat 둘 중 하나로 통일
[Composition] 노드는 가로 일렬, 화살표는 굵은 실선, 캡션은 노드 아래
[Light] 깔끔한 광원, 그림자 약간만 (가독성 우선)
[Layout] 16:9 비율, 좌우 여백 10%, 제목 영역 상단 15%
[Text rules] 노드 라벨(짧은 명사구, 굵은 sans-serif 24pt 느낌), "no Lorem ipsum", "exact labels: query, retriever, vector DB, LLM, output"
[Constraints] no random icons, no extra arrows, 노드는 정확히 5개
[Output] 1920×1080 (또는 1536×1024 valid 사이즈), PNG, quality high
```

핵심 포인트:
- **노드/화살표 개수를 정확한 숫자로 명시**
- 라벨은 따옴표로 정확히 인용
- isometric vs flat 등 스타일을 한 가지로 픽스

---

## 3. Product Shot (제품 광고/상세 페이지)

```text
[Purpose] 제품 상세 페이지 hero 이미지 — [제품명]
[Required elements] 제품 본체, 패키지 텍스트(있다면 그대로 보존), 보조 소품 1-2개
[Context] 미니멀 스튜디오 또는 lifestyle (target 명시)
[Style] 카탈로그 photorealistic, sharp focus on product
[Composition] hero angle (3/4 또는 정면), 제품이 화면 중앙 or 황금분할
[Light / material] 부드러운 keylight + fill, 제품 표면 반사 자연스럽게, 그림자 부드러운 contact shadow
[Layout] 카피 영역 우측 30% 비워두기 (whitespace for copy)
[Text rules] 패키지 텍스트는 정확히 보존, "no extra text in scene"
[Constraints] no watermark, no competitor logo, 제품 형태 정확, edge 깨끗하게, no halo
[Output] 2048×1152 PNG quality high (혹은 webp + compression 90)
```

핵심 포인트:
- 제품 형태 보존이 최우선 → 편집 모드(`-i product.png`)로 시작 권장
- 카피 공간 명시 → 마케팅 후속 단계에서 텍스트 오버레이 가능
- 패키지 텍스트는 **정확히 보존** 명시 안 하면 OCR-깨짐 발생

---

## 4. UI Mockup (앱/웹 화면)

```text
[Purpose] 모바일 앱 홈 화면 mockup — [기능명]
[Required elements] 상단 네비게이션, 검색 바, 카드 리스트 4개, 하단 탭 바
[Context] iPhone 15 Pro 프레임 (또는 device-free)
[Style] iOS 17 스타일 (또는 Material 3), realistic UI rendering
[Composition] 정면 device shot, 또는 화면만 (390×844 영역)
[Light] 평면 (UI는 그림자 최소)
[Layout] iOS Safe Area 준수, 카드 spacing 16pt 느낌
[Text rules] 헤더 제목(SF Pro Bold), 카드 제목(짧은 명사구), 본문(2줄 truncate), 정확한 메뉴명 명시 / placeholder는 "Lorem"이 아니라 도메인 적합 텍스트
[Constraints] no Apple/Google 로고 (분쟁 방지), 컴포넌트 밀도 적절, 인터랙션 상태(default vs pressed) 명시
[Output] 390×844 (또는 16배수 근사: 384×832), PNG, quality high
```

핵심 포인트:
- **iOS/Material 명시 필수** — 모호하면 generic AI UI가 나옴
- placeholder 텍스트는 도메인 어휘로 (Lorem ipsum은 unprofessional)
- Apple/Google 로고 회피 제약 → 라이선스 분쟁 방지

---

## 5. Character Concept (일관성 중요)

```text
[Purpose] 강의 마스코트 캐릭터 — 정면, 측면, 후면 3-shot turnaround
[Required elements] 캐릭터 본체, 의상 layer (top/bottom/accessory), 식별 가능한 props
[Context] 화이트/회색 배경 (turnaround sheet)
[Style] 2D illustration, flat color + soft shading
[Composition] 가로 1:3 비율 — 정면, 측면(좌), 후면 균등 배치
[Light] 평면 광 (캐릭터 디자인 시트는 그림자 최소)
[Layout] 3 view 균등 간격, 각 view 발끝 정렬
[Text rules] view 라벨(작은 회색 텍스트) — "Front" / "Side" / "Back"
[Constraints] identity 유지: 머리 색/스타일/얼굴 비례/의상 디테일 동일, no pose 변경, no expression 변경
[Output] 2048×682 (or 2048×1152 with bottom margin), PNG, quality high
```

핵심 포인트:
- **identity anchor 반복**이 핵심 — 머리 색/얼굴 비례/의상을 매 generation마다 정확히 같게 명시
- 후속 이미지를 만들 때 첫 결과를 `-i` 입력으로 넣어 편집 모드로 일관성 유지
- 표정/포즈를 바꿀 때만 그 변경만 명시 ("change only expression to smiling, keep everything else identical")

---

## 공통 권장 워크플로우

1. **카테고리 식별** → 위 패턴 중 하나 선택
2. **slot 채우기** → `scripts/compose_prompt.py`로 brief를 11-slot으로 확장
3. **사이즈 검증** → `scripts/check_size.py --size WxH`로 사전 확인
4. **첫 시도 quality=low** ($0.005-0.009) → 구도/구성 점검
5. **만족 시 high로 재실행** ($0.165-0.211) → 최종 자산
6. **결과 드리프트 시** → `prompt-contract.md`의 "Iteration by Subtraction" 매핑으로 빠진 slot 보강
