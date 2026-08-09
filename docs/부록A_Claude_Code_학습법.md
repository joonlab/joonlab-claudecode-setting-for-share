# Claude Code 학습 모드 — 진행 방식과 공식 문서

> CLAUDE.md "Claude Code 학습 모드"에서 분리(2026-08-02).
> 트리거("Claude Code 가르쳐줘" 등)와 핵심 규칙은 본문에 남아 있다.

## 왜 보정이 필요한가

`claude-code-guide` 서브에이전트는 Haiku 모델로 동작하므로 부정확한 답변을 낼 수 있다.
**확신 없는 답을 그대로 가르치면 틀린 것을 가르치는 것이다.**

1. **초기 답변** — `claude-code-guide` 에이전트로 먼저 답한다
2. **추가 질문 또는 정확성 의심 시** — 공식 문서를 직접 가져와 검증·보정한다
3. **학습 확인** — 설명 후 AskUserQuestion 으로 퀴즈를 내 사용자가 직접 따라하게 한다

## 진행 예시

```
사용자: "Hooks가 뭐야?"
→ claude-code-guide로 설명
→ "직접 해볼래요?" 물으면 단계별 실습 안내
→ 답변이 부정확하면 공식 문서를 가져와서 정확히 재설명
→ AskUserQuestion으로 이해도 퀴즈
```

## 공식 문서

**현행 정본은 `code.claude.com/docs`** 다. (구 `docs.anthropic.com/en/docs/claude-code` 는
오래된 표기 — 2026-08-01 팩트체크 문서가 인용한 경로가 `code.claude.com/docs/en/...` 이다.
접속이 안 되면 두 도메인을 모두 시도할 것.)

```
code.claude.com/docs/en/overview
code.claude.com/docs/en/cli-usage
code.claude.com/docs/en/hooks
code.claude.com/docs/en/memory
code.claude.com/docs/en/mcp
code.claude.com/docs/en/settings
code.claude.com/docs/en/workflows        ← Dynamic Workflows
code.claude.com/docs/en/agents
code.claude.com/docs/en/checkpointing
code.claude.com/docs/en/ide-integrations
code.claude.com/docs/en/github-actions
```

## ⚠️ 문서보다 바이너리가 정본인 경우가 있다

훅 이벤트 목록·훅 출력 스키마 같은 것은 **설치된 바이너리에서 직접 확인**하는 편이 확실하다.
문서에 없거나 뒤늦게 반영되는 항목이 있기 때문이다. 실제로 2026-08-02 에
"PostCompact 훅으로 컨텍스트를 재주입한다"는 계획이 바이너리 확인으로 뒤집혔다
(PostCompact 는 `additionalContext` 를 지원하지 않는다).

```bash
BIN=~/.local/share/claude/versions/$(claude --version | awk '{print $1}')
LC_ALL=C grep -a -o -E 'hookEventName:E\.literal\("[A-Za-z]+"\)' "$BIN" | sort -u
```
