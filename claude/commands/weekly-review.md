---
description: 주간 리뷰 — PKM·인박스·세션 활동을 집계해 위클리 노트 초안을 생성하고 ~/PKM/15_Reviews에 저장
---
주간 리뷰를 실행한다. AKM Index L2(주기 리뷰) 루프의 핵심 커맨드다.

## 절차
1. **집계** (병렬 실행):
   - `python3 ~/.claude/scripts/pkm-lint.py` — PKM 무결성
   - `python3 ~/.claude/scripts/instruction-audit.py` — 지시 계층 드리프트·중복 감사 (P1)
   - `~/.claude/scripts/secret-scan.sh` — 정기 시크릿 스캔 (H3·X4)
   - `python3 ~/.claude/scripts/pkm-search.py status` — 검색 색인 커버리지 (C3)
   - `python3 ~/.claude/scripts/sync-adapters.py` — 런타임 어댑터 재생성 (X1, 드리프트 구조적 차단)
   - `python3 ~/.claude/scripts/skill-usage-stats.py` — 스킬 사용 빈도·미사용 후보 (H2)
   - `tail -5 ~/.claude/logs/pkm-search-misses.log 2>/dev/null` — 검색 실패 쿼리 리콜 점검 (C3)
   - `~/.claude/audit-journal.md` 최근 항목 — 지난주 감사 추이를 노트 '시스템 개선'에 요약
   - PKM 신규/갱신: `find ~/PKM -name "*.md" -mtime -7 | wc -l` + 폴더별 분포
   - 인박스: `find ~/Desktop/00_인박스 -type f | wc -l`
   - 정리로그: `ls ~/Desktop/99_보관/_정리로그/ | grep -c "$(date +%Y-%m)"` 및 최근 7일 항목
   - 세션 활동: `find ~/.claude/projects -name "*.jsonl" -mtime -7 | wc -l`
   - 최근 7일 날짜별 프로젝트: `ls -dt ~/Desktop/10_프로젝트/날짜별/2026/2026* | head`
2. **직전 리뷰 읽기**: `~/PKM/15_Reviews/`의 최신 노트에서 "다음 주 우선순위"를 가져와 이행 여부를 대조한다.
3. **초안 작성**: `~/PKM/15_Reviews/weekly_[YYYY-Wnn]_[YYMMDD].md`에 15_Reviews/llms.txt의 문서 구조대로 작성. 집계는 에이전트가 채우고, 회고·우선순위는 사용자에게 AskUserQuestion으로 1회 확인받아 확정한다.
4. **등재**: 15_Reviews/llms.txt 목록 테이블에 1줄 추가.
5. **git 커밋**: `cd ~/PKM && git add -A && git commit -m "docs: 주간 리뷰 YYYY-Wnn"`.
6. **AKM 백로그 점검**: 미완료 항목(LangSmith·Netlify 키 로테이션, Time Machine 설정, L2 4주 연속 실행 등)을 노트의 '시스템 개선' 섹션에 체크리스트로 유지한다.
7. **인박스 트리아지**: 00_인박스가 10건 이상이면 각 파일을 읽기 전용으로 분류(유형·제안 목적지·근거)해 사용자 승인 후 이동한다 — 이동은 반드시 정리로그(moves.csv+summary.md) 작성. 별칭·중복은 휴지통 후보로 표시만 하고 승인받는다.

## 출력 계약
- 저장 경로: `~/PKM/15_Reviews/weekly_[YYYY-Wnn]_[YYMMDD].md` (NFC 파일명)
- 요약(집계 수치 + 우선순위 3)을 채팅에도 표시
