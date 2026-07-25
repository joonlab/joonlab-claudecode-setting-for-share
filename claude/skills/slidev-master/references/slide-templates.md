# Slidev 슬라이드 템플릿

재사용 가능한 슬라이드 패턴 모음.

## 타이틀 슬라이드

### 표준 타이틀

```markdown
---
layout: cover
background: /cover-image.jpg
class: text-center
---

# 프레젠테이션 제목

## 부제목 또는 태그라인

발표자 이름 · 날짜/이벤트
```

### 미니멀 타이틀

```markdown
---
layout: cover
class: text-center
---

# 프레젠테이션 제목

By 발표자 이름
```

### 그라데이션 배경 타이틀

```markdown
---
layout: cover
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%)
class: text-center text-white
---

# 모던 프레젠테이션

## 혁신적인 솔루션

팀 이름 · 2025 Q1
```

## 섹션 구분

### 심플 섹션

```markdown
---
layout: section
---

# Part 2: 구현
```

### 스타일 섹션

```markdown
---
layout: section
background: linear-gradient(to right, #4facfe, #00f2fe)
class: text-white
---

# 기술 심층 분석

고급 개념과 패턴
```

### 번호 섹션

```markdown
---
layout: section
background: /section-bg.jpg
class: text-white
---

# 03

성능 최적화
```

## 콘텐츠 슬라이드

### 불릿 포인트

```markdown
---
layout: default
---

# 핵심 기능

<v-clicks>

- 기능 1: 빠르고 반응적
- 기능 2: 사용하기 쉬움
- 기능 3: 고도로 커스터마이징 가능
- 기능 4: 오픈 소스

</v-clicks>
```

### 2단 비교

```markdown
---
layout: two-cols
---

# 기존 방식

- 수동 프로세스
- 시간 소모적
- 오류 발생 쉬움
- 확장성 제한

::right::

# 우리의 솔루션

- 자동화된 워크플로우
- 즉각적인 결과
- 신뢰성 높음
- 무한 확장 가능
```

### 문제-해결

```markdown
---
layout: two-cols
---

# 문제

현재 시스템의 어려움:

- 성능 병목
- 복잡한 설정
- 개발자 경험 저조
- 유연성 부족

::right::

# 해결

우리의 접근 방식:

- 10배 빠른 처리
- 제로 설정
- 직관적인 API
- 플러그 앤 플레이 아키텍처
```

## 코드 슬라이드

### 기본 코드 블록

````markdown
---
layout: default
---

# 예제 코드

```typescript {all|1-3|5-7|all}
interface User {
  id: number
  name: string
}

const user: User = {
  id: 1,
  name: 'Alice'
}
```
````

### 코드 비교 (Before/After)

````markdown
---
layout: two-cols
---

# Before

```javascript
var users = []
for (var i = 0; i < data.length; i++) {
  users.push(data[i].name)
}
```

::right::

# After

```javascript
const users = data.map(u => u.name)
```
````

### 라이브 코드 에디터

````markdown
---
layout: two-cols
---

# 인터랙티브 데모

```typescript {monaco-run}{height:300px}
interface Product {
  name: string
  price: number
}

const products: Product[] = [
  { name: 'Laptop', price: 999 },
  { name: 'Mouse', price: 29 }
]

const total = products.reduce(
  (sum, p) => sum + p.price,
  0
)

console.log(`Total: $${total}`)
```

::right::

# 기능

- 완전한 TypeScript 지원
- IntelliSense
- 브라우저에서 코드 실행
- 즉각적인 피드백
````

### 코드 + 설명

````markdown
---
layout: two-cols
---

```python {1|3-5|7-9|all}
def fibonacci(n):
    """피보나치 수열 계산"""
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

# 처음 10개 숫자 생성
for i in range(10):
    print(fibonacci(i))
```

::right::

# 분석

<v-clicks>

1. **기본 케이스** - n ≤ 1 처리
2. **재귀 호출** - 이전 두 수의 합
3. **루프** - 시퀀스 생성

</v-clicks>
````

## 이미지/미디어 슬라이드

### 이미지 + 캡션

```markdown
---
layout: image-right
image: /architecture-diagram.png
backgroundSize: contain
---

# 시스템 아키텍처

3계층 아키텍처의 보장:

- 확장성
- 유지보수성
- 성능
```

### 전체 화면 이미지

```markdown
---
layout: image
image: /hero-image.jpg
backgroundSize: cover
class: text-white
---

# 영감을 주는 인용

"디자인은 어떻게 보이느냐가 아니라 어떻게 작동하느냐다."

— Steve Jobs
```

### 비디오 임베드

```markdown
---
layout: default
---

# 제품 데모

<Youtube id="dQw4w9WgXcQ" width="800" />

워크플로우를 간소화하는 방법을 확인하세요
```

### 나란히 이미지

```markdown
---
layout: two-cols
---

![Before](/before.png)

**Before**: 복잡한 인터페이스

::right::

![After](/after.png)

**After**: 깔끔하고 모던한 디자인
```

## 데이터/통계 슬라이드

### 큰 숫자

```markdown
---
layout: fact
---

# 10,000+

전 세계 활성 사용자
```

### 통계 그리드

```markdown
---
layout: center
---

# 숫자로 보기

<div class="grid grid-cols-3 gap-8 text-center">
  <div>
    <div class="text-5xl font-bold text-blue-500">99.9%</div>
    <div class="text-xl mt-2">가동 시간</div>
  </div>
  <div>
    <div class="text-5xl font-bold text-green-500">< 100ms</div>
    <div class="text-xl mt-2">응답 시간</div>
  </div>
  <div>
    <div class="text-5xl font-bold text-purple-500">24/7</div>
    <div class="text-xl mt-2">지원</div>
  </div>
</div>
```

### 간트 차트

````markdown
---
layout: center
---

# 프로젝트 타임라인

```mermaid
gantt
    title 프로젝트 일정
    dateFormat YYYY-MM-DD
    section 기획
    요구사항    :a1, 2025-01-01, 30d
    설계       :a2, after a1, 20d
    section 개발
    프론트엔드  :b1, after a2, 45d
    백엔드     :b2, after a2, 50d
    section 테스트
    QA 테스트  :c1, after b1, 20d
```
````

## 다이어그램 슬라이드

### 플로우차트

````markdown
---
layout: center
---

# 결정 흐름

```mermaid {theme: 'neutral', scale: 0.8}
graph TD
    A[시작] --> B{작동 중?}
    B -->|예| C[건드리지 말 것]
    B -->|아니오| D{내가 고장냈나?}
    D -->|예| E[수리하기]
    D -->|아니오| F[남 탓하기]
    E --> B
    C --> G[끝]
    F --> G
```
````

### 시퀀스 다이어그램

````markdown
---
layout: default
---

# API 흐름

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Database
    Client->>API: POST /users
    API->>Database: INSERT user
    Database-->>API: User created
    API-->>Client: 201 Created
```
````

### 마인드맵

````markdown
---
layout: center
---

# 프로젝트 구조

```mermaid
mindmap
  root((프로젝트))
    프론트엔드
      컴포넌트
      페이지
      스타일
    백엔드
      API
      데이터베이스
      인증
    DevOps
      CI/CD
      모니터링
      배포
```
````

## 인용/문장 슬라이드

### 인용문

```markdown
---
layout: quote
---

"위대한 일을 하는 유일한 방법은 하는 일을 사랑하는 것이다."

— Steve Jobs
```

### 굵은 문장

```markdown
---
layout: statement
---

# 우리는 개발의 미래를 바꾸고 있습니다
```

### Call to Action

```markdown
---
layout: center
class: text-center
---

# 시작할 준비가 되셨나요?

<div class="mt-12">
  <a href="https://example.com" class="text-2xl px-8 py-4 bg-blue-500 text-white rounded-lg">
    무료로 시작하기
  </a>
</div>

신용카드 불필요 · 14일 체험판
```

## 마지막 슬라이드

### 감사 인사

```markdown
---
layout: end
class: text-center
---

# 감사합니다!

## 질문 있으신가요?

이메일: your.email@example.com

Twitter: @yourhandle
```

### 다음 단계

```markdown
---
layout: default
---

# 다음 단계

<v-clicks>

1. **다운로드** 스타터 킷
2. **가입** 커뮤니티 Slack
3. **따라하기** 튜토리얼
4. **빌드** 첫 번째 프로젝트

</v-clicks>

---

링크: https://example.com/get-started
```

### 연락처 정보

```markdown
---
layout: center
class: text-center
---

# 연락하기

<div class="grid grid-cols-3 gap-8 mt-12 text-xl">
  <div>
    <div class="i-mdi:email text-4xl mb-2" />
    <div>hello@example.com</div>
  </div>
  <div>
    <div class="i-mdi:twitter text-4xl mb-2" />
    <div>@yourhandle</div>
  </div>
  <div>
    <div class="i-mdi:github text-4xl mb-2" />
    <div>github.com/you</div>
  </div>
</div>
```

## 고급 패턴

### 점진적 공개

```markdown
---
layout: default
---

# 구현 단계

<v-clicks depth="2">

1. **설정**
   - 의존성 설치
   - 환경 구성
2. **개발**
   - 코드 작성
   - 테스트 추가
3. **배포**
   - 프로덕션 빌드
   - 서버 배포

</v-clicks>
```

### 애니메이션 진입

```markdown
---
layout: center
---

<div
  v-motion
  :initial="{ x: -80, opacity: 0 }"
  :enter="{ x: 0, opacity: 1, transition: { duration: 800 } }"
>

# 환영합니다

## 멋진 것을 만들어 봅시다

</div>
```

### 분할 콘텐츠 + 애니메이션

```markdown
---
layout: two-cols
---

<div v-click>

# 과제

현재 솔루션:
- 너무 복잡함
- 너무 비쌈
- 너무 느림

</div>

::right::

<div v-after>

# 우리의 답

우리가 제공하는 것:
- 단순함
- 경제성
- 속도

</div>
```

## 비디오 발표 패턴

### 오프닝 훅

```markdown
---
layout: center
class: text-center
---

# 왜 코드가 계속 충돌할까요?

<v-click>

그 답은 여러분을 놀라게 할 수 있습니다...

</v-click>

<!--
[HOOK] 공감가는 문제로 시작

극적인 효과를 위해 잠시 멈춤

[click] 티저 공개 - 호기심 유발
-->
```

### 개념 소개

```markdown
---
layout: two-cols
layoutClass: gap-16
---

# 스마트 포인터

<v-clicks>

- **무엇:** 자동 메모리 관리
- **왜:** 메모리 누수 방지
- **어떻게:** RAII 패턴

</v-clicks>

::right::

<v-click>

```cpp
auto ptr = std::make_unique<int>(42);
// 자동으로 해제됨!
```

</v-click>

<!--
[click] 개념 명확히 정의
[click] 동기 설명
[click] 메커니즘 힌트
[click] 구체적인 예시 표시
-->
```

## 사용 팁

1. **플레이스홀더 교체**: 제목, 콘텐츠, 경로, URL 업데이트
2. **스타일 조정**: 클래스, 색상, 크기 필요에 맞게 수정
3. **발표자 노트 추가**: 슬라이드 끝에 `<!-- 노트 -->` 포함
4. **레이아웃 커스터마이징**: 필요시 레이아웃 타입 변경
5. **철저히 테스트**: 발표 전 모든 슬라이드 미리보기
