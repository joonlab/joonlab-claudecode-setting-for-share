# marketer_agent — 역할 정의

> 5컬럼 표 1행 = 이 파일 1개. 4단계를 **하나도 비우지 말 것**(빈칸이면 pre-commit 훅이 경고, mermaid 없으면 커밋 차단).

## 구조도 (mermaid) ★여기를 내 사업 맥락으로 채운다

```mermaid
graph LR
    USER[리서치 완료<br/>_______] --> IN[1. 입력<br/>변수 추출: _______]
    IN --> DEC{2. 판단<br/>예산 500만↑?}
    DEC -->|미만: 자동| EXEC[3. 실행<br/>맞춤 메시지 초안]
    DEC -->|이상: 승인| APPROVE[👤 대표 승인]
    APPROVE -->|OK| EXEC
    APPROVE -->|반려| LOG_R[로그: 반려]
    EXEC --> MCP1[(MCP: gmail<br/>초안 저장 · dry-run)]
    MCP1 --> EX{4. 예외처리<br/>저장 성공?}
    EX -->|성공| LOG_S[로그: draft_saved]
    EX -->|실패| RETRY[1회 재시도 → 사람 알림]
    RETRY --> DEC
    LOG_S --> OUT[대표 일일 요약]
    LOG_R --> OUT
```

---

## 4단계 설명란

### 역할 한 줄
신규 리드에게 **업종·예산 맞춤 제안 메시지 초안**을 만든다. 발송은 대표 승인 후.

### 1. 입력
- **트리거**: researcher_agent의 리서치 결과가 도착하면 깨어난다.
- **추출 변수**: `name`, `industry`, `budget`, `deadline`, `research_summary`
- 변수가 하나라도 비면 → 실행 안 하고 사람에게 되물음.

### 2. 판단
- `budget < 500만` → 초안 생성까지 **자동**. `budget >= 500만` → **대표 승인 게이트**.
- 애매하면 승인 쪽. (규칙은 CLAUDE.md §3 상속)

### 3. 실행 (MCP)
- 도구: `gmail MCP` — **초안 저장까지만**(발송 아님, dry-run).
- 멱등성: 같은 리드에 두 번 돌아도 초안 1개만 (lead_id 기준 dedup).

### 4. 예외처리
- 초안 생성 실패 → 1회 재시도 → 여전히 실패면 대표 알림.
- 성공/실패 모두 `logs/` 에 표준 항목 기록. **로그 없이 끝나는 경로 금지.**

## 출력 로그 형식 (예)
```
2026-07-24T10:12:19 | marketer_agent | 실행 | lead=김OO(카페,300만) | draft_saved id=d_882 | success | none
```

## ⑤ 검증 스텝 (전원 필수)
초안 생성 후 **gen-eval 채점 프롬프트를 한 번 더 던져** `{scores, total, verdict: pass|retry}` 를 받고 그 결과를 `logs/` 에 1줄 남긴다. → "출력이 충분히 좋은가"를 사람이 매번 안 보고도 지키는 품질 게이트.
