---
description: 에이전트 파이프라인 실행. 사용법 /pipeline agent1 -> agent2 -> agent3 [컨텍스트]
---

# Agent Pipeline Command

에이전트 파이프라인 실행 요청입니다.

## 요청 분석

**입력**: `$ARGUMENTS`

## 파이프라인 파싱

입력에서 `->`로 구분된 에이전트 체인을 파싱:
- 예: `generator -> validator -> fixer` = 3단계 파이프라인
- 마지막 `->` 이후 에이전트가 아닌 텍스트는 컨텍스트로 처리

## 실행 지침

### Step 1: 파이프라인 분석

각 에이전트의 역할과 데이터 흐름을 분석:
1. 각 단계의 입력/출력 정의
2. 의존 관계 확인
3. 병렬 가능 구간 식별

### Step 2: 실행 계획 출력 (필수!)

---

## 파이프라인 실행 계획

**파이프라인**: `$ARGUMENTS`
**총 단계**: N개

### 데이터 흐름

```
[입력/컨텍스트]
       │
       ▼
┌──────────────────────────────────┐
│ Stage 1: agent-name-1            │
│ ─────────────────────────────────│
│ 입력: 사용자 요청                  │
│ 처리: {작업 설명}                  │
│ 출력: {출력 형태}                  │
└──────────────┬───────────────────┘
               │ 결과 전달
               ▼
┌──────────────────────────────────┐
│ Stage 2: agent-name-2            │
│ ─────────────────────────────────│
│ 입력: Stage 1 결과                │
│ 처리: {작업 설명}                  │
│ 출력: {출력 형태}                  │
└──────────────┬───────────────────┘
               │
               ▼
           [최종 결과]
```

### 예상 흐름

| Stage | 에이전트 | 작업 | 예상 결과 |
|:-----:|----------|------|-----------|
| 1 | `agent-1` | 작업 설명 | 출력물 설명 |
| 2 | `agent-2` | 작업 설명 | 출력물 설명 |
| ... | ... | ... | ... |

---

### Step 3: 순차 실행

각 단계를 순서대로 실행하며, 이전 단계의 결과를 다음 단계의 프롬프트에 포함:

**Stage 1 실행:**
```
Task(subagent_type="agent-1", prompt="[초기 컨텍스트]", description="Stage 1: ...")
```

**Stage 2 실행 (Stage 1 완료 후):**
```
Task(subagent_type="agent-2", prompt="이전 단계 결과:\n{stage1_result}\n\n다음 작업: ...", description="Stage 2: ...")
```

### Step 4: 중간 결과 보고

각 단계 완료 시:
```
## Stage N 완료: agent-name

**상태**: 성공 / 실패
**결과 요약**: ...
**다음 단계로 전달**: ...

---
Stage N+1 시작...
```

### Step 5: 파이프라인 완료 보고

```
## 파이프라인 실행 완료

### 실행 요약
| Stage | 에이전트 | 상태 | 주요 결과 |
|:-----:|----------|:----:|-----------|
| 1 | agent-1 | ✅ | 결과 요약 |
| 2 | agent-2 | ✅ | 결과 요약 |

### 최종 결과
{마지막 단계의 결과물}

### 후속 작업 제안
- 필요시 추가 작업 제안
```

---

## 특수 문법

### 병렬 단계 (쉼표)
```
/pipeline [generator, analyzer] -> validator
```
= generator와 analyzer를 병렬 실행 후, 둘 다 완료되면 validator 실행

### 조건부 실행 (?)
```
/pipeline generator -> validator -> fixer?
```
= fixer는 validator가 실패한 경우에만 실행

### 반복 (*)
```
/pipeline generator -> [validator -> fixer]*3
```
= validator-fixer 사이클을 최대 3회 반복 (validator 통과시 종료)

---

## 사용 예시

### 기본 파이프라인
```
/pipeline slidev-generator -> slidev-validator
```

### 검증-수정 루프
```
/pipeline generator -> [validator -> fixer]*3 새 슬라이드 5개 추가
```

### 병렬 생성 후 검증
```
/pipeline [section1-gen, section2-gen] -> validator -> fixer?
```
