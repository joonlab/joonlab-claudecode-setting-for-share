# Slidev 레이아웃 레퍼런스

## 레이아웃 사용법

```yaml
---
layout: layout-name
---
```

## 내장 레이아웃 (17개)

### 1. cover
**목적**: 프레젠테이션 오프닝 타이틀 슬라이드

```markdown
---
layout: cover
background: /cover-image.jpg
class: text-center
---

# 프레젠테이션 제목

## 부제목

발표자 이름 · 날짜/이벤트
```

**옵션:**
- `background`: 이미지 URL 또는 그라데이션
- `class`: CSS 클래스 (text-center, text-left)

---

### 2. default
**목적**: 표준 콘텐츠 레이아웃

```markdown
---
layout: default
---

# 슬라이드 제목

- 불릿 포인트 1
- 불릿 포인트 2
- 불릿 포인트 3
```

---

### 3. center
**목적**: 수직/수평 중앙 정렬

```markdown
---
layout: center
---

# 중앙 정렬 제목

모든 콘텐츠가 중앙에 배치됨
```

---

### 4. section
**목적**: 섹션 구분자

```markdown
---
layout: section
background: linear-gradient(to right, #667eea, #764ba2)
class: text-white
---

# Part 2: 구현
```

---

### 5. statement
**목적**: 굵은 문장, 핵심 메시지

```markdown
---
layout: statement
---

# 굵은 문장

지원 텍스트
```

---

### 6. fact
**목적**: 통계, 데이터 강조

```markdown
---
layout: fact
---

# 95%

달성 성공률
```

---

### 7. quote
**목적**: 인용문

```markdown
---
layout: quote
---

"디자인은 어떻게 보이느냐가 아니라 어떻게 작동하느냐다."

— Steve Jobs
```

---

### 8. end
**목적**: 마지막 슬라이드

```markdown
---
layout: end
---

# 감사합니다

질문 있으신가요?

your.email@example.com
```

---

### 9. two-cols
**목적**: 2단 레이아웃

```markdown
---
layout: two-cols
---

# 왼쪽 컬럼

왼쪽 콘텐츠

::right::

# 오른쪽 컬럼

오른쪽 콘텐츠
```

**슬롯:**
- 기본: 왼쪽 컬럼
- `::right::`: 오른쪽 컬럼

---

### 10. two-cols-header
**목적**: 헤더 + 2단 분할

```markdown
---
layout: two-cols-header
---

# 전체 너비 헤더

양쪽 컬럼에 걸침

::left::

왼쪽 콘텐츠

::right::

오른쪽 콘텐츠
```

**슬롯:**
- 기본: 헤더 (전체 너비)
- `::left::`: 왼쪽 컬럼
- `::right::`: 오른쪽 컬럼

---

### 11. image-left
**목적**: 왼쪽 이미지, 오른쪽 콘텐츠

```markdown
---
layout: image-left
image: /diagram.png
backgroundSize: contain
---

# 설명 제목

- 포인트 1
- 포인트 2
- 포인트 3
```

**옵션:**
- `image`: 이미지 경로 (필수)
- `backgroundSize`: cover | contain (기본: cover)

---

### 12. image-right
**목적**: 오른쪽 이미지, 왼쪽 콘텐츠

```markdown
---
layout: image-right
image: /architecture.png
backgroundSize: contain
---

# 시스템 아키텍처

다이어그램 설명
```

---

### 13. image
**목적**: 전체 화면 이미지 배경

```markdown
---
layout: image
image: /background.jpg
backgroundSize: cover
---

# 이미지 위 제목

이미지 위에 오버레이되는 콘텐츠
```

---

### 14. iframe
**목적**: 전체 화면 웹페이지 임베드

```markdown
---
layout: iframe
url: https://github.com/slidevjs/slidev
---
```

**참고:** 추가 콘텐츠 표시 안 됨

---

### 15. iframe-left
**목적**: 왼쪽 웹페이지, 오른쪽 콘텐츠

```markdown
---
layout: iframe-left
url: https://example.com
---

# 이 사이트 소개

- 기능 1
- 기능 2
```

---

### 16. iframe-right
**목적**: 오른쪽 웹페이지, 왼쪽 콘텐츠

```markdown
---
layout: iframe-right
url: https://sli.dev
---

# Slidev 공식 사이트

왼쪽 콘텐츠, 오른쪽 라이브 사이트
```

---

### 17. none
**목적**: 완전 커스텀 컨트롤용 빈 레이아웃

```markdown
---
layout: none
---

<div class="absolute inset-0 flex items-center justify-center">
  <h1>완전 커스텀</h1>
</div>
```

## 레이아웃 선택 가이드

| 사용 케이스 | 권장 레이아웃 |
|------------|--------------|
| 타이틀 슬라이드 | cover |
| 섹션 구분 | section |
| 표준 콘텐츠 | default |
| 짧은 인용 | center |
| 큰 숫자/통계 | fact |
| 긴 인용문 | quote |
| 비교 | two-cols |
| 이미지 + 텍스트 | image-left/right |
| 전체 이미지 | image |
| 라이브 웹사이트 | iframe/iframe-left/right |
| 마지막 슬라이드 | end |
| 커스텀 디자인 | none |

## 커스텀 레이아웃

`./layouts/custom-name.vue`에 생성:

```vue
<template>
  <div class="slidev-layout my-custom-layout">
    <div class="header">
      <slot name="header" />
    </div>
    <div class="content">
      <slot />
    </div>
    <div class="footer">
      <slot name="footer" />
    </div>
  </div>
</template>

<style scoped>
.my-custom-layout {
  padding: 2rem;
}
</style>
```

사용:
```markdown
---
layout: custom-name
---

::header::
헤더 콘텐츠

메인 콘텐츠

::footer::
푸터 콘텐츠
```

## 자주 사용하는 패턴

### Before/After 비교

```markdown
---
layout: two-cols
---

# Before

```js
var x = 1
```

::right::

# After

```js
const x = 1
```
```

### 이미지 + 점진적 설명

```markdown
---
layout: image-right
image: /diagram.png
backgroundSize: contain
---

# 아키텍처

<v-clicks>

- 레이어 1: 프레젠테이션
- 레이어 2: 비즈니스 로직
- 레이어 3: 데이터 액세스

</v-clicks>
```

### 라이브 데모 + 설명

```markdown
---
layout: iframe-left
url: http://localhost:3000
---

# 직접 해보세요

1. 버튼 클릭
2. 이름 입력
3. 결과 확인

<!-- 발표자 노트: 개발 서버 실행 확인 -->
```
