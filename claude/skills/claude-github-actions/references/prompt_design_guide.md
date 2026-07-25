# 프롬프트 설계 가이드

## 기본 구조

Claude Code Action의 `direct_prompt`는 다음 구조를 따른다:

```
TASK: [작업의 전체 목표를 한 문장으로]

STEP 1 - [단계 제목] (MANDATORY):
[구체적 지시사항]
[실행할 명령이 있으면 bash 코드 블록으로 명시]

STEP 2 - [단계 제목] (MANDATORY):
[구체적 지시사항]

VERIFICATION CHECKPOINT:
- [검증 항목 1: ls, cat 등으로 결과물 확인]
- [검증 항목 2: 파일 내용 검증]

STEP N - GIT COMMIT (MANDATORY):
```bash
git add [파일들]
git commit -m "[커밋 메시지]"
git push origin main
```

SUCCESS CRITERIA:
- [ ] [완료 조건 1]
- [ ] [완료 조건 2]
- [ ] [완료 조건 3]
```

## 핵심 원칙

### 1. 순차 실행 명시
각 단계에 번호를 매기고 (MANDATORY) 표기로 건너뛰지 않도록 강제한다.

### 2. bash 코드 블록으로 실행 명령 명시
Claude가 추론 없이 바로 실행할 수 있도록 정확한 명령을 제공한다.

```
STEP 2 - 파일 생성 (MANDATORY):
Create the file using this exact command:
```bash
cat > output.md << 'EOF'
# Title
Content here
EOF
```
```

### 3. VERIFICATION CHECKPOINT 포함
중간 결과물을 확인하는 단계를 삽입한다.

```
VERIFICATION CHECKPOINT:
- Run `ls -la output/` to verify files were created
- Run `wc -l output/result.md` to verify content is not empty
- If any check fails, retry the previous step
```

### 4. SUCCESS CRITERIA 체크리스트
최종 완료 조건을 명확히 한다.

### 5. 에러 처리 지시
실패 시 행동을 명시한다.

```
If the API returns an error, retry up to 3 times with 10-second intervals.
If still failing, create a file `error_log.txt` with the error details and commit it.
```

## 나쁜 예시 vs 좋은 예시

### BAD: 모호한 지시
```
뉴스를 수집해서 정리해주세요.
```

### GOOD: 구체적 단계별 지시
```
TASK: BBC News 헤드라인을 수집하여 daily-news.md로 정리

STEP 1 - 웹 접근 (MANDATORY):
Use chrome-devtools MCP to navigate to https://www.bbc.com/news
Wait 5 seconds for page to fully load.

STEP 2 - 데이터 추출 (MANDATORY):
Use evaluate_script to run:
```javascript
JSON.stringify(
  Array.from(document.querySelectorAll('h3[data-testid="card-headline"]'))
    .slice(0, 10)
    .map(el => el.textContent.trim())
)
```

STEP 3 - 파일 생성 (MANDATORY):
Create `daily-news.md` with format:
```markdown
# Daily News - [오늘 날짜]
1. [헤드라인 1]
2. [헤드라인 2]
...
```

VERIFICATION CHECKPOINT:
- `ls daily-news.md` 파일 존재 확인
- `wc -l daily-news.md` 최소 5줄 이상 확인

STEP 4 - GIT COMMIT (MANDATORY):
```bash
git add daily-news.md
git commit -m "chore: update daily news [날짜]"
git push origin main
```

SUCCESS CRITERIA:
- [ ] daily-news.md 파일 생성됨
- [ ] 최소 5개 이상 헤드라인 포함
- [ ] git commit + push 완료
```
