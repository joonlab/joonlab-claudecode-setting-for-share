# `/goal` 완료 조건 예시 모음

SKILL.md의 패턴을 도메인별로 채운 예시다. `/goal`은 **자연어 완료 조건**을 받으므로, 라벨 양식이 아니라 한 문장(필요시 여러 절)에 3요소를 녹인다: **측정 가능한 종료 상태 + 검증 방법(실행+출력 노출) + 제약 (+무인 실행 시 턴 절)**.

> 핵심 재확인: 평가자(기본 Haiku)는 도구를 실행하지 않고 **대화에 드러난 것만** 본다. 그러니 조건은 "Claude가 검증을 *실제로 실행하고 그 출력을 보여준다*"는 형태여야 한다.

---

## 공식 문서 verbatim 예시 (https://code.claude.com/docs/en/goal)

```
/goal all tests in test/auth pass and the lint step is clean
```
```
claude -p "/goal CHANGELOG.md has an entry for every PR merged this week"
```

공식이 제시한 적합 사용 사례(원문 요지):
- 모듈을 새 API로 마이그레이션 — 모든 호출부가 컴파일되고 테스트 통과할 때까지
- 설계 문서 구현 — 모든 수용 기준이 충족될 때까지
- 큰 파일을 집중된 모듈들로 분할 — 각 파일이 크기 예산 이하가 될 때까지
- 라벨된 이슈 백로그 처리 — 큐가 빌 때까지

---

## 예시 1 — 코딩: 프레임워크/ API 마이그레이션

> 작업: "옛 API를 새 API로 전부 마이그레이션"

```
/goal every call site of the old `PaymentsV1` API has been migrated to `PaymentsV2`, verified by running `rg "PaymentsV1" --count` (must print 0) and `npm run build` (exit 0) and `npm test` (all pass) and showing each command's output, without modifying any file under /vendor, or stop after 30 turns
```

**포인트**: 종료 상태(모든 호출부 이전) + 검증(grep 0건 + build + test, **출력 노출 요구**) + 제약(/vendor 불변) + 턴 상한. "제대로"를 *grep 카운트·exit code*로 환원했다.

---

## 예시 2 — 리서치/문서: 출처 달린 보고서

> 작업: "경쟁사 5곳 가격 비교 보고서"

```
/goal the file reports/pricing.md exists and contains a comparison table with exactly 5 competitor rows (A–E) where every numeric cell has a source-URL footnote, verified by printing the table and a count of footnote-less numeric cells (must be 0), without inventing figures (mark unknowns as "확인 불가"), or stop after 20 turns
```

**포인트**: 정성적 리서치도 *행 수 5 · 각주 없는 수치 0 · 파일 존재*라는 셀 수 있는 종료 상태 + 출력 노출로 증명 가능하게 만들었다.

---

## 예시 3 — 데이터/인프라: 캐싱 레이어

> 작업: "Redis 캐싱 레이어 도입해 응답 속도 개선"

```
/goal a Redis cache layer is added to GET /api/catalog/* such that cache on/off responses match, writes invalidate keys, and DB fallback works when Redis is down — verified by running `npm run test:cache` (parity+invalidation+failover suites) and `k6 run load/catalog.js` (p95 < 200ms) and showing both outputs — without changing the API response schema, or stop after 40 turns
```

**포인트**: "성능 좋게"를 *parity/invalidation/failover 테스트 + p95 메트릭*으로 분해하고, 정확성 회귀 방지(스키마 불변)를 제약에 넣었다. 모든 증거를 출력으로 노출.

---

## 완료 조건 변환 빠른 참조 (주관 → 객관 · transcript 증명 가능)

| 작업 유형 | 종료 상태로 쓸 수 있는 것 (모두 "실행+출력 노출"과 함께) |
|---|---|
| 코드 변경 | 빌드 exit 0, 린트 0, 단위/통합/E2E 테스트 통과, 타입 에러 0, grep 카운트 |
| 성능 | 부하 테스트 p50/p95 임계값, 번들/메모리 크기 상한 |
| 마이그레이션 | 호출부/레코드 N개 모두 이전, 잔존 grep 0건, parity 테스트 통과 |
| 리서치/문서 | 항목/행 수, 출처 각주 0누락, 필수 섹션 존재, 파일 생성 |
| 데이터 | 행 수 일치, 스키마 검증 통과, 널/중복 0, 체크섬 일치 |
| 이슈 백로그 | 라벨 큐 0건, 각 항목에 커밋 SHA 노출 |

## 안티패턴 (이렇게 쓰지 말 것)

- ❌ `/goal make the app production-ready` — 주관적, 평가 불가 → 무한 루프
- ❌ `/goal refactor the code nicely and improve performance` — 모호 + 증명 수단 없음
- ❌ 골 조건에 1·2·3 수행 단계를 길게 나열 — 단계는 Claude가 계획함. 평가되는 건 종료 상태뿐
- ❌ 턴 상한 없이 무인+auto로 방치 — 토큰 무한 소비 위험
