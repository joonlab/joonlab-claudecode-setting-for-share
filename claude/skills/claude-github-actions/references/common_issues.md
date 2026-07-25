# Common Issues & Troubleshooting

## 1. CAPTCHA / Bot Detection

**증상:** Google, DuckDuckGo 등 검색엔진에서 CAPTCHA 페이지가 표시됨. Chrome DevTools MCP로 검색 시도 시 검색 결과 대신 봇 탐지 페이지가 나옴.

**원인:** GitHub Actions runner의 IP 주소가 데이터센터 IP로, 검색엔진이 봇으로 탐지함.

**해결:**
- 검색엔진 경유 불가 -- 우회 방법 없음
- 뉴스사이트나 목표 사이트에 **직접 URL로 방문**
- RSS 피드가 있으면 fetch MCP로 RSS XML 직접 요청
- **대안:** Google Custom Search API (유료, API 키 필요), Bing Search API

**프롬프트 설계 시:**
```
# BAD - 검색엔진 사용 시도
"Google에서 '최신 AI 뉴스'를 검색하세요"

# GOOD - 직접 사이트 방문
"https://news.ycombinator.com/ 에 접속하여 상위 뉴스를 수집하세요"
```

---

## 2. Schedule 트리거 권한 오류

**증상:**
```
Failed to setup GitHub token: Error: User does not have write access on this repository
```

**원인:** `claude-code-action`에 `github_token`을 전달하지 않아서, schedule 이벤트에서 기본 토큰 권한이 부족함.

**해결:**
```yaml
- name: Run Claude Code
  uses: anthropics/claude-code-action@v1
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}    # 이 줄 필수
    claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
```

**추가:** job 레벨에서 permissions도 명시:
```yaml
permissions:
  contents: write
  id-token: write
```

---

## 3. Heredoc에서 ${{ }} 치환 오류

**증상:**
```
/home/runner/work/_temp/xxxxx.sh: line X: Bad substitution
```

**원인:** bash heredoc 안에서 `${{ }}` 형태의 GitHub Actions expression이 bash 변수 치환으로 해석됨.

**해결 방법 A - Quoted heredoc 사용:**
```yaml
run: |
  cat > config.json << 'EOF'
  {
    "key": "value"
  }
  EOF
```
`<< 'EOF'` (따옴표 포함)를 사용하면 heredoc 내부의 `$` 문자가 치환되지 않음.

**해결 방법 B - Claude에게 Write 도구로 파일 작성 지시:**
```
프롬프트에서: "Write 도구를 사용하여 /tmp/config.json 파일을 작성하세요"
```
이렇게 하면 heredoc 문제를 완전히 회피할 수 있음.

---

## 4. Git Push 거부

**증상:**
```
! [rejected]        main -> main (fetch first)
error: failed to push some refs
```

**원인:** 동시에 실행된 workflow가 같은 브랜치에 push하여 충돌 발생. 또는 schedule workflow가 여러 번 트리거됨.

**해결:**
```bash
git pull --rebase origin main && git push origin main
```

**프롬프트에 포함할 내용:**
```
Git push 전에 반드시:
1. git pull --rebase origin main
2. 충돌이 있으면 해결
3. git push origin main
```

**예방:** concurrency 설정 추가:
```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

---

## 5. Chrome DevTools 연결 실패

**증상:** chrome-devtools MCP 도구 호출 시 타임아웃 또는 연결 거부 에러.

**원인:**
- Chrome이 설치되지 않음
- `--headless` 플래그 누락
- Chrome 프로세스가 시작되지 않음

**해결:**

1. Chrome 설치 스텝 추가:
```yaml
- name: Setup Chrome
  run: |
    if command -v google-chrome >/dev/null 2>&1; then
      echo "Chrome already installed: $(google-chrome --version)"
    else
      wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
      sudo sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google.list'
      sudo apt-get update
      sudo apt-get install -y google-chrome-stable
    fi
```

2. MCP 설정에서 `--headless` 포함 확인:
```json
"chrome-devtools": {
  "command": "npx",
  "args": ["-y", "chrome-devtools-mcp@latest", "--headless"]
}
```

3. 프롬프트에 Chrome 확인 지시 포함:
```
STEP 0: google-chrome --version 으로 Chrome 설치를 확인하세요.
```

---

## 6. Gmail Token 만료

**증상:**
```
Error: invalid_grant
```
또는 인증 관련 오류로 Gmail API 호출 실패.

**원인:**
- OAuth refresh_token 만료 (Google Cloud 테스트 앱: 7일, 프로덕션: 180일)
- 사용자가 Google 계정에서 앱 접근 권한을 해제
- token.json 시크릿이 오래됨

**해결:**
1. 로컬에서 재인증:
```bash
# 기존 token 삭제
rm token.json

# 재인증 실행 (브라우저가 열림)
node auth.js  # 또는 해당 프로젝트의 인증 스크립트

# 새 token.json 생성됨
```

2. GitHub 시크릿 업데이트:
```bash
# token.json 내용을 시크릿으로 업데이트
gh secret set GMAIL_TOKEN_JSON < token.json
```

3. **장기 해결:** Google Cloud Console에서 앱을 "프로덕션"으로 전환하면 180일로 연장됨.

**예방:** workflow에 토큰 유효성 검사 추가:
```
STEP 1: Gmail API 호출 전에 토큰 유효성을 확인하세요.
실패 시 "TOKEN_EXPIRED" 메시지를 출력하고 중단하세요.
```
