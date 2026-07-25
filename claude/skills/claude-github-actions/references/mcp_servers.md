# Available MCP Servers for GitHub Actions

## 1. sequential-thinking

복잡한 추론을 위한 사고 도구. 다단계 분석, 복잡한 결정이 필요할 때 사용.

- **패키지:** `@modelcontextprotocol/server-sequential-thinking`
- **용도:** 다단계 분석, 복잡한 결정, 전략 수립
- **주요 도구:** `sequentialthinking` -- 단계별 사고 과정을 구조화

```json
{
  "sequential-thinking": {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
  }
}
```

---

## 2. fetch

HTTP fetch 도구. API 호출, 웹 콘텐츠 가져오기에 사용.

- **패키지:** `@anthropics/mcp-server-fetch`
- **용도:** REST API 호출, RSS 피드 수집, JSON 데이터 가져오기, 웹페이지 텍스트 추출
- **주요 도구:** `fetch` -- URL에서 콘텐츠를 가져옴

```json
{
  "fetch": {
    "command": "npx",
    "args": ["-y", "@anthropics/mcp-server-fetch"]
  }
}
```

---

## 3. chrome-devtools

브라우저 자동화. 웹 스크래핑, 스크린샷, 동적 페이지 상호작용에 사용.

- **패키지:** `chrome-devtools-mcp@latest`
- **필수 사전 단계:** Chrome 설치 확인 (GitHub Actions에서는 설치 스텝 필요)
- **필수 플래그:** `--headless` (GitHub Actions 환경에서 디스플레이 없음)

**핵심 도구:**
| 도구 | 용도 |
|------|------|
| `navigate_page` | URL로 페이지 이동 |
| `wait_for` | 요소가 나타날 때까지 대기 |
| `take_screenshot` | 페이지 스크린샷 |
| `evaluate_script` | JavaScript 실행 |
| `click` | 요소 클릭 |
| `fill` | 입력 필드에 텍스트 입력 |

**주의사항:**
- GitHub Actions에서는 반드시 `--headless` 사용
- 검색엔진(Google, DuckDuckGo)은 CAPTCHA로 차단됨 -- 직접 URL 방문만 가능
- Chrome 설치 스텝을 workflow에 포함해야 함

```json
{
  "chrome-devtools": {
    "command": "npx",
    "args": ["-y", "chrome-devtools-mcp@latest", "--headless"]
  }
}
```

---

## 4. filesystem

파일 시스템 접근. 파일 읽기/쓰기, 디렉토리 탐색에 사용.

- **패키지:** `@anthropics/mcp-server-filesystem`
- **용도:** 파일 읽기/쓰기, 디렉토리 목록, 파일 검색
- **참고:** Claude Code 자체에 파일 도구가 있으므로, 추가적인 파일 접근이 필요한 경우에만 사용

```json
{
  "filesystem": {
    "command": "npx",
    "args": ["-y", "@anthropics/mcp-server-filesystem", "/home/runner/work"]
  }
}
```

---

## 전체 MCP 설정 예시

모든 서버를 포함한 `/tmp/mcp-config.json`:

```json
{
  "mcpServers": {
    "sequential-thinking": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
    },
    "fetch": {
      "command": "npx",
      "args": ["-y", "@anthropics/mcp-server-fetch"]
    },
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@latest", "--headless"]
    }
  }
}
```

**workflow에서 설정 파일 생성:**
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
        },
        "chrome-devtools": {
          "command": "npx",
          "args": ["-y", "chrome-devtools-mcp@latest", "--headless"]
        }
      }
    }
    EOF
```
