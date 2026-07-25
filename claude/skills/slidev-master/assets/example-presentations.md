# 예시 프레젠테이션 템플릿

## 1. 기술 발표 (Conference Talk)

```markdown
---
theme: seriph
title: TypeScript Best Practices
author: Your Name
monaco: dev
lineNumbers: true
twoslash: true
transition: slide-left
mdc: true
download: true
exportFilename: typescript-best-practices
aspectRatio: 16/9
fonts:
  sans: Inter
  mono: Fira Code
---

# TypeScript Best Practices

## 2025년에 알아야 할 모든 것

발표자 이름 · Conference Name

<!--
오프닝: 청중과 연결
- 인사
- 간단한 자기소개
- 발표 개요
-->

---
layout: section
---

# Part 1: 타입 시스템 기초

---

# 왜 TypeScript인가?

<v-clicks>

- **타입 안전성**: 런타임 오류 방지
- **개발자 경험**: 우수한 IntelliSense
- **문서화**: 타입이 곧 문서
- **리팩토링**: 자신 있는 코드 변경

</v-clicks>

<!--
[click] 타입 안전성 - 실제 버그 방지 사례
[click] DX - IDE 지원의 강력함
[click] 문서화 - 별도 문서 없이 이해
[click] 리팩토링 - 대규모 변경 가능
-->

---
layout: two-cols
---

# 기본 타입

```typescript {1|3-5|7-9|all}
// Primitive types
const name: string = 'Alice'

// Object types
interface User {
  id: number
  name: string
}

// Union types
type Status = 'pending' | 'done'
```

::right::

<v-clicks>

- **Primitives**: `string`, `number`, `boolean`
- **Objects**: `interface` 또는 `type`
- **Unions**: 여러 타입 중 하나

</v-clicks>

---
layout: center
---

# 핵심 포인트

<div class="text-3xl">
"타입은 문서이자 검증 도구"
</div>

---
layout: end
---

# 감사합니다!

## 질문 있으신가요?

GitHub: @yourhandle
Twitter: @yourhandle
```

---

## 2. 팀 업데이트 (Internal Meeting)

```markdown
---
theme: default
title: Q4 2025 팀 업데이트
author: 팀 리더
transition: fade
mdc: true
---

# Q4 2025 팀 업데이트

## 개발팀 분기 리뷰

2025년 1월 15일

---

# 이번 분기 하이라이트

<v-clicks>

- **신규 기능 5개** 출시 완료
- **성능 30% 개선** 달성
- **신규 팀원 2명** 합류
- **고객 만족도 95%** 달성

</v-clicks>

---
layout: fact
---

# 30%

응답 시간 개선

---
layout: two-cols-header
---

# 프로젝트별 현황

::left::

### 완료된 프로젝트

- 결제 시스템 리팩토링
- 모바일 앱 v2.0
- API 문서 자동화

::right::

### 진행 중

- 대시보드 개선
- 테스트 자동화
- 보안 감사

---

# 다음 분기 목표

<v-clicks depth="2">

1. **기술 부채 해소**
   - 레거시 코드 마이그레이션
   - 테스트 커버리지 80%

2. **신규 기능**
   - 실시간 알림 시스템
   - AI 기반 추천

3. **팀 성장**
   - 시니어 개발자 채용
   - 내부 스터디 운영

</v-clicks>

---
layout: center
---

# 질문 & 토론

피드백 환영합니다
```

---

## 3. 워크샵 자료 (Tutorial)

```markdown
---
theme: default
title: React Hooks 워크샵
author: 강사 이름
monaco: dev
lineNumbers: true
transition: slide-left
mdc: true
drawings:
  persist: true
---

# React Hooks 워크샵

## 초보자를 위한 실습 가이드

강사 이름 · 2025.01

---

# 워크샵 목표

<v-clicks>

- useState, useEffect 이해하기
- 커스텀 Hook 만들기
- 실제 프로젝트에 적용하기

</v-clicks>

---
layout: section
---

# Part 1: useState

---

# useState 기본

```typescript {monaco-run}
import { useState } from 'react'

function Counter() {
  const [count, setCount] = useState(0)

  return (
    <button onClick={() => setCount(count + 1)}>
      Count: {count}
    </button>
  )
}
```

---
layout: two-cols
---

# 실습 1: 투두 리스트

직접 코드를 수정해보세요!

```typescript {monaco}
const [todos, setTodos] = useState<string[]>([])
const [input, setInput] = useState('')

const addTodo = () => {
  // TODO: 새 투두 추가 구현
}
```

::right::

## 목표

<v-clicks>

1. 입력 필드에서 값 받기
2. 버튼 클릭 시 배열에 추가
3. 입력 필드 초기화

</v-clicks>

---
layout: center
---

# 5분 실습 시간

<div class="text-6xl">⏰</div>

막히면 손 들어주세요!

---
layout: section
---

# Part 2: useEffect

---

# useEffect 기본

```typescript {1|3-6|8|all}
import { useEffect } from 'react'

useEffect(() => {
  // 컴포넌트 마운트 시 실행
  console.log('mounted')

  return () => {
    // 클린업 함수
    console.log('unmounted')
  }
}, []) // 의존성 배열

```

---

# 실습 2: 데이터 페칭

```typescript {monaco-run}
const [data, setData] = useState(null)
const [loading, setLoading] = useState(true)

useEffect(() => {
  fetch('https://api.example.com/data')
    .then(res => res.json())
    .then(setData)
    .finally(() => setLoading(false))
}, [])
```

---
layout: end
---

# 수고하셨습니다!

## 추가 자료

- 공식 문서: react.dev/learn
- 코드 저장소: github.com/workshop
```

---

## 4. 제품 소개 (Product Pitch)

```markdown
---
theme: seriph
title: 프로덕트 피치
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%)
class: text-white
transition: slide-left
---

# SuperApp

## 업무 생산성의 새로운 기준

---
layout: center
---

# 이런 경험 있으신가요?

<v-clicks>

- 하루에 **10개 이상의 앱** 오가며 작업
- **중요한 알림** 놓치기
- **컨텍스트 스위칭**으로 집중력 저하

</v-clicks>

---
layout: statement
---

# 하나의 앱으로 모든 것을

---
layout: two-cols
---

# Before

<div class="opacity-50">

- Slack
- Email
- Calendar
- Notion
- Jira
- Figma
- ...

</div>

::right::

# After

<div class="text-green-400 text-6xl font-bold mt-12">

SuperApp

</div>

---
layout: fact
---

# 47%

생산성 향상 (고객 평균)

---

# 핵심 기능

<v-clicks>

- **통합 인박스**: 모든 메시지 한 곳에
- **스마트 캘린더**: AI 일정 관리
- **워크스페이스**: 프로젝트별 모든 도구
- **자동화**: 반복 작업 제거

</v-clicks>

---
layout: center
class: text-center
---

# 지금 시작하세요

<div class="mt-8">
  <a href="#" class="px-8 py-4 bg-white text-purple-600 rounded-lg text-2xl font-bold">
    무료 체험하기
  </a>
</div>

<div class="mt-4 opacity-70">
신용카드 불필요 · 14일 무료 · 언제든 취소
</div>
```

---

## 빠른 시작 체크리스트

새 프레젠테이션 생성 시:

1. [ ] 프레젠테이션 유형 결정 (발표/워크샵/피치)
2. [ ] 적절한 테마 선택 (`default`, `seriph`, etc.)
3. [ ] `.markdownlint.json` 생성
4. [ ] frontmatter 설정 완료
5. [ ] 접근성 스타일 확인 (폰트 크기, 대비)
6. [ ] 섹션 구조 설계
7. [ ] v-clicks로 점진적 공개 적용
8. [ ] 발표자 노트 작성
9. [ ] 미리보기 테스트: `slidev`
10. [ ] PDF 내보내기 테스트: `slidev export`
