---
name: claude-github-actions
description: Claude Code와 GitHub Actions를 결합한 자동화 워크플로우 설계 및 구축 skill. 이 skill은 사용자가 (1) GitHub Actions에서 Claude Code를 활용하는 워크플로우를 만들고 싶을 때, (2) "GitHub Actions", "워크플로우", "자동화", "CI/CD with Claude" 등 키워드를 사용할 때, (3) Chrome DevTools MCP, Gmail API 등 외부 도구와 Claude Code를 GitHub Actions에서 통합하고 싶을 때 사용된다.
---

# Claude GitHub Actions

`anthropics/claude-code-action@v1`을 사용하여 GitHub Actions에서 Claude Code 자동화 워크플로우를 설계하고 구축하는 skill.

## 개요

GitHub Actions runner(ubuntu-latest) 위에서 Claude Code를 실행하여 정기 자동화, 웹 스크래핑, 메일 발송, 코드 생성 등 다양한 작업을 수행한다. MCP 서버(sequential-thinking, fetch, chrome-devtools)를 통합하여 Claude의 도구 사용 능력을 확장하고, `--dangerously-skip-permissions` 모드로 격리 환경에서 안정적으로 실행한다.

## 핵심 아키텍처

### 트리거 유형

| 트리거 | 용도 | 예시 |
|--------|------|------|
| `schedule` (cron) | 정기 자동화 | 매일 뉴스 수집, 주간 리포트 |
| `workflow_dispatch` | 수동 실행 | 테스트, 일회성 작업 |
| `issue_comment` | @claude 멘션 | PR 리뷰, Issue 응답 |

### 필수 permissions

```yaml
permissions:
  contents: write      # 파일 수정 및 push
  id-token: write      # Claude Code Action 인증
  # pull-requests: write  # PR 작업 시 추가
  # issues: write         # Issue 작업 시 추가
```

### github_token 필수 규칙

**schedule 트리거 사용 시 반드시 명시한다:**

```yaml
- uses: anthropics/claude-code-action@v1
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}  # 필수! 없으면 "User does not have write access" 오류
    # 인증 방식 택 1:
    claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}  # OAuth 방식
    # anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}            # API 키 방식
```

### MCP 서버 설정

워크플로우 step에서 `/tmp/mcp-config.json`에 인라인 JSON을 생성한다:

```yaml
- name: Create MCP Config
  run: |
    cat > /tmp/mcp-config.json << 'EOF'
    {
      "mcpServers": {
        "sequential-thinking": {
          "command": "npx",
          "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
        },
        "fetch": {
          "command": "npx",
          "args": ["-y", "@anthropics/mcp-server-fetch"]
        }
      }
    }
    EOF
```

사용 가능한 MCP 서버 전체 목록은 `references/mcp_servers.md` 참조.

MCP 서버는 npx로 자동 설치되므로 별도 설치 step이 불필요하다.

## Chrome DevTools MCP 패턴

GitHub Actions에서 headless Chrome을 통해 웹 페이지에 접근하고 데이터를 추출한다.

상세 설정 및 도구 목록은 `references/chrome_devtools_pattern.md` 참조.

### 핵심 요약

- ubuntu-latest에 Chrome 기본 설치됨
- MCP 설정: `"chrome-devtools-mcp@latest", "--headless"`
- 주요 도구: `navigate_page`, `wait_for`, `take_screenshot`, `evaluate_script`
- **CAPTCHA 회피**: GitHub Actions IP는 Google/DuckDuckGo 등에서 봇 탐지됨. 검색엔진 대신 대상 사이트에 직접 접근한다.

## Gmail API 통합 패턴

GitHub Actions에서 Gmail API로 메일을 전송한다.

상세 설정 및 코드는 `references/gmail_api_pattern.md` 참조.

### 핵심 요약

1. `credentials.json` + `token.json`을 GitHub Secrets에 저장
2. 워크플로우에서 파일로 복원: `echo '${{ secrets.GMAIL_CREDENTIALS_JSON }}' > credentials.json`
3. Python 의존성 설치: `google-auth`, `google-auth-oauthlib`, `google-api-python-client`
4. 첨부파일: `MIMEMultipart('mixed')` + `MIMEBase` 사용

## 프롬프트 설계 원칙

Claude Code Action의 `direct_prompt`를 효과적으로 작성하는 원칙.

상세 가이드 및 예시는 `references/prompt_design_guide.md` 참조.

### 핵심 규칙

1. **STEP 번호 + (MANDATORY)**: 순차 실행을 강제한다
2. **bash 코드 블록**: 실행할 명령을 정확히 명시한다
3. **VERIFICATION CHECKPOINT**: 중간 결과물을 ls, cat 등으로 확인한다
4. **SUCCESS CRITERIA**: 체크리스트로 완료 조건을 명확히 한다
5. **에러 처리**: 실패 시 행동을 명시한다

### 프롬프트 구조 템플릿

```
TASK: [목표]

STEP 1 - [단계명] (MANDATORY):
[지시사항 + bash 코드 블록]

VERIFICATION CHECKPOINT:
- [확인 항목]

STEP N - GIT COMMIT (MANDATORY):
git add / commit / push

SUCCESS CRITERIA:
- [ ] [조건]
```

## Git 자동화

### checkout 설정

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0  # 전체 히스토리 (git log 필요 시)
```

### commit + push 패턴

프롬프트에 다음을 포함한다:

```
STEP N - GIT COMMIT (MANDATORY):
```bash
git config user.name "github-actions[bot]"
git config user.email "github-actions[bot]@users.noreply.github.com"
git add [파일들]
git commit -m "[커밋 메시지]

Co-Authored-By: Claude <noreply@anthropic.com>"
git pull --rebase origin main
git push origin main
```
```

`git pull --rebase`는 concurrent runs에 의한 push 충돌을 방지한다.

## 시행착오에서 배운 교훈

| 문제 | 원인 | 해결책 |
|------|------|--------|
| "User does not have write access" | schedule 트리거에서 github_token 누락 | `github_token: ${{ secrets.GITHUB_TOKEN }}` 명시 |
| 검색엔진 CAPTCHA | GitHub Actions runner IP 봇 탐지 | 대상 사이트 직접 방문 |
| YAML heredoc에서 `${{ }}` 치환 오류 | GitHub Actions가 heredoc 내부도 치환 | Write 도구로 파일 생성 권장 |
| git push 실패 | concurrent runs에 의한 충돌 | `git pull --rebase` 선행 |
| Claude가 단계를 건너뜀 | 프롬프트에 강제성 부족 | (MANDATORY) 표기 + VERIFICATION CHECKPOINT |
| Permission denied | 대화형 승인 불가 | `--dangerously-skip-permissions` 사용 (GitHub Actions 격리 환경에서 안전) |

## 비용 모니터링

| 워크플로우 복잡도 | 예상 비용 (실행당) | 비고 |
|-------------------|-------------------|------|
| 단순 (파일 생성, git push) | ~$0.37 | API 호출 최소 |
| 중간 (웹 스크래핑 + 정리) | ~$0.80 | MCP 도구 사용 |
| 복잡 (다단계 + 메일 발송) | ~$1.78 | 긴 프롬프트 + 다수 도구 |

cron 간격 설정 시 월간 비용을 계산한다:
- 매일 1회 ($0.80) = 월 ~$24
- 매시간 ($0.80) = 월 ~$576 (주의)

## 워크플로우 생성 절차

사용자가 새 워크플로우를 요청하면 다음 순서로 진행한다:

### 1. 요구사항 파악

확인할 항목:
- 트리거 유형 (schedule/dispatch/comment)
- 필요한 MCP 도구 (chrome-devtools, fetch, sequential-thinking)
- 외부 API (Gmail, Slack 등)
- 출력물 형태 (파일 생성, PR, Issue, 메일 등)

### 2. 워크플로우 파일 생성

`references/workflow_template.yml`을 기반으로 `.github/workflows/` 에 워크플로우 파일을 생성한다.

### 3. MCP 설정 구성

필요한 MCP 서버만 선택하여 `/tmp/mcp-config.json` 생성 step을 작성한다.

| MCP 서버 | 용도 |
|----------|------|
| `sequential-thinking` | 복잡한 추론이 필요한 작업 |
| `fetch` | URL에서 콘텐츠 가져오기 |
| `chrome-devtools` | 웹 브라우징, 스크린샷, JS 실행 |

### 4. 프롬프트 설계

`references/prompt_design_guide.md`의 원칙에 따라 단계별 프롬프트를 작성한다. 반드시 VERIFICATION CHECKPOINT와 SUCCESS CRITERIA를 포함한다.

### 5. GitHub Secrets 안내

사용자에게 필요한 Secrets 등록을 안내한다:

| Secret | 필수 여부 | 설명 |
|--------|-----------|------|
| `CLAUDE_CODE_OAUTH_TOKEN` | 인증 택 1 | Claude Code OAuth 토큰 |
| `ANTHROPIC_API_KEY` | 인증 택 1 | Anthropic API 키 |
| `GMAIL_CREDENTIALS_JSON` | Gmail 사용 시 | OAuth credentials |
| `GMAIL_TOKEN_JSON` | Gmail 사용 시 | 인증 토큰 |

### 6. 테스트 및 디버깅

1. `workflow_dispatch`로 수동 실행하여 테스트
2. Actions 탭에서 로그 확인
3. 실패 시 프롬프트 조정 (단계 세분화, 검증 강화)

## 파일 구조

```
claude-github-actions/
├── SKILL.md                              # 이 문서
├── assets/
│   └── workflow_template.yml             # 워크플로우 YAML 템플릿 (Schedule + @claude 멘션)
└── references/
    ├── chrome_devtools_pattern.md        # Chrome DevTools MCP 상세
    ├── gmail_api_pattern.md              # Gmail API 통합 상세
    ├── prompt_design_guide.md            # 프롬프트 설계 가이드
    ├── common_issues.md                  # 트러블슈팅 가이드 (6가지 주요 이슈)
    └── mcp_servers.md                    # MCP 서버 전체 목록 및 설정
```
