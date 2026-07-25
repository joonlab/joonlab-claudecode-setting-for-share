# researcher_agent — 역할 정의

> 읽기 전용 에이전트. **첫 MCP로 붙이기 가장 안전한 대상**(web/fetch = 읽기라 부작용 0).

## 구조도 (mermaid) ★여기를 내 사업 맥락으로 채운다

> 아래 빈칸을 내 사업 맥락으로 채우면 완성. 렌더링 안 돼도 괜찮습니다 — **텍스트 구조만 맞으면 통과.**

```mermaid
graph LR
    USER[신규 리드 1건<br/>_______] --> IN[1. 입력<br/>변수 추출: _______]
    IN --> DEC{2. 판단<br/>읽기만 → 자동}
    DEC -->|자동| EXEC[3. 실행<br/>업종·시장 1차 조사]
    EXEC --> MCP1[(MCP: fetch/web_search)]
    MCP1 --> EX{4. 예외처리<br/>검색 성공?}
    EX -->|성공| LOG_S[로그: success]
    EX -->|실패| RETRY[1회 재시도 → '조사 없음' 플래그]
    RETRY --> LOG_F[로그: fail]
    LOG_S --> OUT[marketer_agent로 전달]
    LOG_F --> OUT
```

---

## 4단계 설명란

### 1. 입력
- **트리거**: 신규 리드 1건 발생(폼 제출/시트 추가).
- **추출 변수**: `name`, `industry`, `company`

### 2. 판단
- 읽기만 하므로 승인 게이트 **없음**. (CLAUDE.md §3 — 읽기는 자동)

### 3. 실행 (MCP)
- 도구: `fetch`/`web_search` MCP — 업종 동향·경쟁사 1차 요약.
- **연결 인정 기준**: `logs/` 에 호출 1줄이 남아야 인정 ("로그 없는 호출 = 안 한 것").

### 4. 예외처리
- 검색 실패 → 1회 재시도 → 실패 시 "조사 없음" 플래그로 넘김(파이프라인은 안 멈춤).
- 성공/실패 모두 `logs/` 기록.

## 출력 로그 형식 (예)
```
2026-07-24T10:11:52 | researcher_agent | 실행 | fetch(카페 마케팅 동향) | summary_len=420 | success | none
```
