# Chrome DevTools MCP 패턴

## MCP 설정

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@latest", "--headless"]
    }
  }
}
```

## Chrome 설치 확인 (ubuntu-latest)

ubuntu-latest에는 Chrome이 기본 설치되어 있다. 설치되지 않은 경우:

```yaml
- name: Install Chrome
  run: |
    if ! command -v google-chrome &> /dev/null; then
      wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
      echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" | sudo tee /etc/apt/sources.list.d/google-chrome.list
      sudo apt-get update
      sudo apt-get install -y google-chrome-stable
    fi
```

## 핵심 도구

| 도구 | 용도 | 예시 |
|------|------|------|
| `navigate_page` | URL 이동 | 뉴스 사이트, 웹 앱 접근 |
| `wait_for` | 요소/시간 대기 | 페이지 로딩 대기 |
| `take_screenshot` | 스크린샷 캡처 | 결과 확인, 디버깅 |
| `evaluate_script` | JS 실행 | DOM 조작, 데이터 추출 |
| `click` | 요소 클릭 | 버튼, 링크 클릭 |
| `fill` | 폼 입력 | 검색어 입력 |

## CAPTCHA 회피 전략

GitHub Actions runner IP는 주요 검색엔진에서 봇으로 탐지된다:

| 사이트 | 상태 | 대안 |
|--------|------|------|
| Google 검색 | CAPTCHA 발생 | 직접 URL 접근 |
| DuckDuckGo | CAPTCHA 발생 | 직접 URL 접근 |
| Bing | 제한적 | 직접 URL 접근 |
| 뉴스 사이트 (BBC, Reuters 등) | 정상 접근 | 직접 방문 |
| 공공 API | 정상 접근 | API 직접 호출 |

**권장 패턴**: 검색엔진 대신 대상 사이트에 직접 접근한다.

```
# BAD: Google 검색 → CAPTCHA
navigate_page("https://www.google.com/search?q=...")

# GOOD: 뉴스 사이트 직접 방문
navigate_page("https://www.bbc.com/news")
```

## 웹 스크래핑 프롬프트 예시

```
STEP 1 - 웹 페이지 접근 (MANDATORY):
Use chrome-devtools MCP to navigate to https://example.com/page
Wait for page to fully load using wait_for tool.

STEP 2 - 데이터 추출 (MANDATORY):
Use evaluate_script to extract data:
```javascript
document.querySelectorAll('.article-title').forEach(el => console.log(el.textContent))
```

STEP 3 - 스크린샷 확인 (MANDATORY):
Take a screenshot to verify the page loaded correctly.

VERIFICATION CHECKPOINT:
- Screenshot shows expected content
- Extracted data is not empty
```
