# ops_agent — 역할 정의

> 세 번째 에이전트(심화). **3개 병렬**(researcher / marketer / ops)을 완성하는 조각.

## 구조도 (mermaid) ★여기를 내 사업 맥락으로 채운다

```mermaid
graph LR
    USER[제안 발송됨<br/>_______] --> IN[1. 입력<br/>변수 추출: 고객·희망일정]
    IN --> DEC{2. 판단<br/>일정 확정?}
    DEC -->|후보 제안: 자동| EXEC[3. 실행<br/>가능 시간 조회]
    DEC -->|확정: 승인| APPROVE[👤 대표 승인]
    APPROVE -->|OK| EXEC
    APPROVE -->|반려| LOG_R[로그: 반려]
    EXEC --> MCP1[(MCP: calendar/sheets<br/>조회 · 등록은 승인 후)]
    MCP1 --> EX{4. 예외처리<br/>충돌 있나?}
    EX -->|없음| LOG_S[로그: proposed]
    EX -->|충돌| RETRY[후보 3개 재제시 → 사람에게]
    RETRY --> LOG_F[로그: conflict]
    LOG_S --> OUT[대표 확인]
    LOG_F --> OUT
```

---

## 4단계 설명란

### 역할 한 줄
제안이 나간 뒤 **미팅 일정 후보를 잡아** 대표 확인까지 올린다.

### 1. 입력
- **트리거**: marketer_agent의 제안이 발송(또는 초안 저장)되면 깨어난다.
- **추출 변수**: `customer`, `preferred_window`, `duration`

### 2. 판단
- **후보 제안**까지는 자동 / **일정 확정·초대 발송**은 대표 승인. (CLAUDE.md §3)

### 3. 실행 (MCP)
- 도구: `calendar` 또는 `sheets` MCP — **조회·후보 제안까지만**(등록·초대 발송은 승인 후).

### 4. 예외처리
- 일정 충돌 시 → 후보 3개를 다시 제시하고 사람에게 넘김.
- 성공/실패 모두 `logs/` 기록.

## 출력 로그 형식 (예)
```
2026-07-24T10:30:05 | ops_agent | 실행 | customer=김OO | proposed=3안 | success | 대표확인대기
```
