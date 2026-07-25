# Founder OS 하네스 킷

서울AI허브 · AI Native CEO 역량 구현 프로그램 (W7 14회차) 실습 배포용.
**Claude Code가 내 프로젝트에서 지켜야 할 규칙·안전장치·도구를 한 벌로 묶은 스타터 킷**입니다.

> 👉 **처음이라면 [`여기부터_시작하세요.md`](여기부터_시작하세요.md) 부터 여세요.**
> 설치는 킷 폴더에서 `claude` 를 열고 이렇게 말하면 끝납니다:
> `SETUP_클로드에게.md 파일을 읽고, 이 하네스 킷을 이 폴더에 설치해줘.`

## 폴더 구조

```
founder-os-harness-kit/
├── 여기부터_시작하세요.md      # ← 사람이 먼저 읽는 3단계 가이드
├── SETUP_클로드에게.md         # ← Claude가 읽고 실행하는 설치 지시서
├── README.md                   # 이 파일
├── CLAUDE.md                   # 하네스 규칙 (승인·MCP·로그·금지사항)
├── .gitignore
├── .mcp.json.example           # MCP 점진 연결 예제 (읽기부터)
├── .claude/
│   ├── settings.json           # 프로젝트 설정 + 훅 등록 (크로스플랫폼)
│   ├── hooks/
│   │   ├── guard_dangerous.py  # PreToolUse: rm -rf 등 파괴 명령 실제 차단 (레벨 3)
│   │   ├── session_checklist.py# SessionStart: 하네스 체크리스트 상기
│   │   └── pre-commit          # git 커밋 게이트 (빈 에이전트·로그 누락 차단, POSIX sh)
│   ├── skills/
│   │   ├── agent-log/          # 표준 7항목 로그 1줄
│   │   └── gen-eval/           # 출력 채점 → pass/retry → 로그
│   └── commands/
│       ├── new-agent.md        # /new-agent <역할명>
│       └── gen-eval.md         # /gen-eval [텍스트]
├── agents/                     # 4단계 구조도 견본 3종
│   ├── researcher_agent/AGENT.md
│   ├── marketer_agent/AGENT.md
│   └── ops_agent/AGENT.md
├── mcp/
│   └── mcp_점진_시나리오.md
└── logs/
    ├── README.md
    └── sample.log
```

## 하네스의 핵심 한 줄

> **문서에 적어두기만 하면 레벨 2 (사람 의지). 시스템(훅)이 막아야 레벨 3 (강제).**
> 이 킷의 `guard_dangerous.py`(파괴 명령 차단)와 `pre-commit`(커밋 게이트)이 그 레벨 3을 실물로 보여줍니다.

## 안전 기본값

- `rm -rf`·강제 push·`git init`(기존 repo) 은 기본 거부/차단.
- `.env`·토큰·`.mcp.json`(실키 포함 가능)·OS 캐시는 커밋 제외. **단 `logs/` 는 커밋 대상.**
- 실제 외부 발송 MCP는 기본 미포함 (승인 게이트 + dry-run 확보 후 사용자가 직접 연결).

---
제작: 박준 · 문의는 오픈채팅방 / 실습 현장에서.
