# GitHub 명령어집 (gh CLI)

> CLAUDE.md "GitHub 작업" 절에서 분리한 것. 계정·권한·행동규칙은 CLAUDE.md 본문에 남기고,
> 이 문서는 손이 기억 못 하는 플래그 조합을 찾을 때 본다.

계정 `<내-깃허브-계정>` · 권한 `repo`, `workflow`, `gist`, `read:org` (private 포함 전체 접근)

## Repo 생성
```bash
gh repo create <repo-name> --private --description "설명"
gh repo create <repo-name> --public  --description "설명"
gh repo create <repo-name> --private --source=. --push   # 현재 폴더를 새 repo로
```

## 코드 업로드 — 새 프로젝트
```bash
cd /path/to/project
git init
git add .
git commit -m "Initial commit"
gh repo create <repo-name> --private --source=. --push
```

## 코드 업로드 — 기존 repo
```bash
git add .
git commit -m "커밋 메시지"
git push origin main
```

## 클론
```bash
gh repo clone <내-깃허브-계정>/<repo-name>
```

## PR / Issue
```bash
gh pr create --title "제목" --body "설명"
gh issue create --title "제목" --body "설명"
gh pr list
gh issue list
```

## 읽기 전용 MCP 도구
- `github-fetcher/fetch-file` — 특정 파일 내용
- `github-fetcher/fetch-subdir-tree` — 디렉토리 구조
