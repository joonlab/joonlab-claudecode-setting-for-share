# `/goal` 동작 메커니즘 — 검증된 공식 사실 + 출처

이 파일은 goal-prompt-builder 스킬의 사실 근거다. 모든 항목은 2026-06-03 기준 1차 출처(Anthropic 공식 Claude Code 문서)에서 검증됨. 스킬이 골 조건을 설계할 때 이 사실들을 전제로 한다.

## 정본 출처
- **[Tier1] 공식 문서**: https://code.claude.com/docs/en/goal — *"Keep Claude working toward a goal"*
- (보강, 공식과 일치) [Tier2] Daily Dose of DS: https://blog.dailydoseofds.com/p/claude-codes-goal-command
- (보강) [Tier2] Jason Croucher, Medium: https://medium.com/@jason.croucher/claude-code-goal-a-field-guide-with-games-f6f3b617ce5b

## 핵심 메커니즘 (공식 원문 기반)

1. **정의**: `/goal`은 완료 조건을 설정하면, 매 턴 사용자 프롬프트 없이 그 조건을 향해 계속 작업하는 기능. 조건이 충족되면 자동으로 해제된다.
   > "The `/goal` command sets a completion condition and Claude keeps working toward it without you prompting each step. … The goal clears automatically once the condition is met."

2. **버전 요구**: Claude Code **v2.1.139 이상** (2026-05-11 출시).

3. **평가자 = 작고 빠른 모델, transcript만 본다 (★스킬의 핵심 근거)**:
   > "After each turn, a small fast model checks whether the condition holds. If not, Claude starts another turn…"
   > "The evaluator judges your condition against what Claude has surfaced in the conversation. It doesn't run commands or read files independently, so write the condition as something Claude's own output can demonstrate."
   - 기본 평가 모델: Haiku. 평가자는 yes/no + 짧은 사유 반환. "no"면 그 사유가 다음 턴 가이드로 들어감.
   - 구조: **session-scoped prompt-based Stop hook의 wrapper**. trust 다이얼로그 수락 필요. `disableAllHooks` 또는 managed `allowManagedHooksOnly` 설정 시 사용 불가.

4. **좋은 조건의 3요소 (공식)**:
   - One measurable end state (테스트 결과 / 빌드 exit code / 파일 개수 / 빈 큐)
   - A stated check (어떻게 증명할지 — "`npm test` exits 0", "`git status` is clean")
   - Constraints that matter (도중에 바뀌면 안 되는 것 — "no other test file is modified")
   - 조건 최대 길이 **4,000자**.
   - 무인 실행 시 턴/시간 절 권장: "include a turn or time clause in the condition, such as `or stop after 20 turns`."

5. **사용법·옵션**:
   - `/goal <condition>`: 조건 설정. 이미 활성 골이 있으면 교체. 설정 즉시 조건을 디렉티브 삼아 첫 턴 시작(별도 프롬프트 불필요). `◎ /goal active` 인디케이터. 세션당 1개.
   - `/goal` (인자 없음): 상태 표시(조건·경과시간·평가된 턴 수·토큰 소비·평가자 최근 사유).
   - `/goal clear`: 조기 종료. 별칭: `stop`, `off`, `reset`, `none`, `cancel`. `/clear`(새 대화)도 활성 골 제거.
   - 비대화형: `claude -p "/goal <condition>"` — headless/desktop/Remote Control 지원, Ctrl+C 중단.
   - 재개: `--resume`/`--continue` 시 활성 골 복원(조건 유지, 단 턴 수·타이머·토큰 baseline 리셋).

6. **공식 적합 사용 사례**:
   - 모듈을 새 API로 마이그레이션 — 모든 호출부 컴파일·테스트 통과까지
   - 설계 문서 구현 — 모든 수용 기준 충족까지
   - 큰 파일 분할 — 각 파일이 크기 예산 이하까지
   - 라벨된 이슈 백로그 처리 — 큐가 빌 때까지

7. **공식 verbatim 예시**:
   - `/goal all tests in test/auth pass and the lint step is clean`
   - `claude -p "/goal CHANGELOG.md has an entry for every PR merged this week"`

## 함정 (공식 + 평판 출처 교차검증)

- **주관/모호 조건**("improve the dashboard", "production-ready", "looks good")은 평가자가 검증 불가 → 무한 루프 또는 환각성 성공.
- **Transcript 의존 맹점**: Claude가 깨진 작업을 자신있게 요약만 해도 통과로 보일 수 있음 → 조건에 *실제 실행 + 출력 노출*을 요구해 증거를 강제.
- **내장 토큰 예산 없음** → 무인 실행 시 `or stop after N turns` 필수.
- **복합 목표**는 순차 `/goal`로 분리.
- (운영) auto mode + `/goal` = 완전 무인. CLAUDE.md에 수용 기준을 적어두면 가정 오류 감소.

## 직접 겪은 것 (요약)
- **무한 루프**: 수용 기준이 모호하면 `/goal`이 스스로 "아직 아니다"를 반복한다. 해제는 `/goal clear`.
  기준에 **관측 가능한 종료 조건**(파일이 생겼는지·테스트가 통과하는지)을 넣으면 재발하지 않는다.
- **작업 방식 스펙트럼**: 한 번에 끝나는 일은 그냥 프롬프트로, 반복·수렴이 필요한 일만 `/goal`로.
  둘 다 아닌 것(대규모 병렬)은 워크플로 쪽이 맞다.
