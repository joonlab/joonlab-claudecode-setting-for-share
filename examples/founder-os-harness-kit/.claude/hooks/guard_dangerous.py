#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
guard_dangerous.py — PreToolUse 훅 (Bash 명령 검문소)

역할: CLAUDE.md §7 '금지사항'을 **문서(레벨 2)에서 강제(레벨 3)로** 끌어올린다.
      되돌릴 수 없는 파괴적 명령을 Claude가 실행하기 '직전에' 시스템이 막는다.

동작:
  - Bash 도구가 아니면 통과.
  - 아래 위험 패턴에 걸리면 exit code 2 로 '차단' (사유를 Claude에게 되돌려준다).
  - 그 외에는 통과 (exit 0).
  - 훅 자체에서 오류가 나면 절대 정상 작업을 막지 않는다 → 통과(fail-open).

이 파일은 교보재입니다. 패턴을 직접 늘려보며 '내 사업의 금지사항'을 시스템에 박아보세요.
"""
import sys
import json
import re

# (정규식, 사람이 읽을 사유) — 필요하면 여기에 내 규칙을 추가하세요.
DANGEROUS = [
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f", "rm -rf 계열: 폴더를 통째로, 되돌릴 수 없게 삭제합니다."),
    (r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r", "rm -fr 계열: 폴더를 통째로, 되돌릴 수 없게 삭제합니다."),
    (r":\s*\(\s*\)\s*\{.*\|.*&",       "fork bomb: 시스템을 마비시킬 수 있습니다."),
    (r"\bmkfs\b",                       "mkfs: 디스크를 포맷합니다."),
    (r"\bdd\b.*\bof=/dev/",             "dd of=/dev/...: 디스크에 직접 써서 데이터를 파괴합니다."),
    (r"\bgit\s+push\b.*(--force|\s-f\b).*(main|master)", "main/master로 강제 push: 남의 커밋을 덮어씁니다."),
    (r">\s*/dev/sd[a-z]",              "블록 디바이스에 직접 리다이렉트: 디스크를 파괴합니다."),
]


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        sys.exit(0)
    data = json.loads(raw)

    # PreToolUse 입력에서 도구 이름과 명령을 꺼낸다.
    tool = data.get("tool_name", "")
    if tool != "Bash":
        sys.exit(0)

    command = (data.get("tool_input") or {}).get("command", "")
    if not command:
        sys.exit(0)

    for pattern, reason in DANGEROUS:
        if re.search(pattern, command, re.IGNORECASE):
            msg = (
                "\n⛔ [하네스 차단] 이 명령은 CLAUDE.md §7 금지사항에 걸립니다.\n"
                f"   이유: {reason}\n"
                f"   명령: {command.strip()[:200]}\n"
                "   → 정말 필요하면 사람이 터미널에서 직접, 확인 후 실행하세요.\n"
                "   (이 차단은 .claude/hooks/guard_dangerous.py 가 만든 '레벨 3' 강제입니다.)\n"
            )
            # exit code 2 = 도구 실행을 막고, stderr 를 Claude에게 되돌려준다.
            print(msg, file=sys.stderr)
            sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # 훅 버그가 정상 작업을 막으면 안 된다 → 조용히 통과.
        sys.exit(0)
