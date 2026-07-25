#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
session_checklist.py — SessionStart 훅

역할: 세션을 열 때마다 '이 프로젝트의 하네스 규칙'을 Claude에게 한 번 상기시킨다.
      (여기서 stdout으로 출력한 내용은 세션 컨텍스트에 얹혀서, Claude가 규칙을 잊지 않게 한다.)

출력을 내 사업 규칙으로 바꿔보세요 — 그게 바로 '지시 자산'을 시스템에 박는 연습입니다.
"""
import sys

CHECKLIST = """[Founder OS 하네스 활성화됨]
- 승인 원칙: 외부 발송·결제·삭제는 반드시 대표 승인. 애매하면 자동 아님. (CLAUDE.md §3)
- MCP 점진: 읽기 → 메모쓰기(dry-run) → 외부발송. 한 방향으로만. (§4)
- 로그: 모든 에이전트 호출은 logs/ 에 표준 7항목 1줄. '로그 없는 호출 = 안 한 것'. (§5)
- 파괴 명령(rm -rf 등)은 훅이 실제로 차단함. (§7)"""


def main():
    print(CHECKLIST)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(0)
