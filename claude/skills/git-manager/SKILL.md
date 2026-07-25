---
name: git-manager
description: |
  프로젝트를 Git으로 버전 관리하고, 비텍스트 파일은 Hugging Face Hub에서 동기화 관리하는 skill.
  이 skill은 사용자가 (1) "Git으로 관리해줘", "버전 관리해줘", "Git 초기화해줘" 등을 요청하거나,
  (2) 프로젝트의 버전 관리 설정을 요청하거나,
  (3) .git 폴더가 있는 프로젝트에서 버전 관련 요청(이전 버전, 되돌리기, 커밋, 히스토리 등)을 할 때 사용된다.
  트리거 키워드: "git 관리", "버전 관리", "git init", "커밋해줘", "이전 버전", "되돌려줘", "롤백"

---

# Git + Hugging Face 동기화 버전 관리

## ⚠️ 필수 행동 규칙 (반드시 따를 것)

### Git 초기화/설정 요청 시
1. **반드시** 아래 .gitignore 템플릿 사용 (비텍스트 파일 전체 제외)
2. **반드시** `.hf-sync.json` 파일 생성
3. 기존 비텍스트 파일이 있으면 **먼저 HF에 업로드** 후 Git 커밋

### 커밋 요청 시 ("커밋해", "커밋해줘" 등)
1. **먼저** 비텍스트 파일 존재 여부 확인:
   ```bash
   find . -type f \( -name "*.jpg" -o -name "*.JPG" -o -name "*.jpeg" -o -name "*.png" -o -name "*.gif" -o -name "*.pdf" -o -name "*.docx" -o -name "*.xlsx" -o -name "*.pptx" -o -name "*.csv" -o -name "*.pkl" -o -name "*.mp4" -o -name "*.mp3" -o -name "*.zip" \) 2>/dev/null
   ```
2. 비텍스트 파일이 있으면:
   - **절대 바로 git commit 하지 말 것**
   - HuggingFace에 먼저 업로드
   - .hf-sync.json 업데이트
   - 그 후 Git 커밋 (텍스트 파일만)
3. `.gitignore`에 해당 확장자가 없으면 **먼저 추가**

### 금지 사항
- ❌ 비텍스트 파일을 Git에 직접 커밋
- ❌ .gitignore 없이 또는 불완전한 .gitignore로 커밋
- ❌ .hf-sync.json 없이 비텍스트 파일 관리

---

## 핵심 원칙

**텍스트 파일만 Git에서 관리, 나머지는 모두 Hugging Face에서 동기화 관리**

```
Git (로컬)                      Hugging Face
├── 텍스트 파일 ─────────────── 버전 관리 ✅
│   ├── *.txt, *.md
│   ├── *.py, *.js, *.ts
│   ├── *.json, *.yaml
│   ├── *.html, *.css
│   └── 기타 코드/설정 파일
│
└── 비텍스트 파일 ─────────────→ HF 동기화 버전 관리 ✅
    ├── 이미지 (*.jpg, *.png, *.gif, *.webp, *.svg, *.ico)
    ├── 문서 (*.pdf, *.docx, *.pptx, *.xlsx, *.hwp)
    ├── 데이터 (*.csv, *.pkl, *.h5, *.parquet)
    ├── 모델 (*.pt, *.pth, *.onnx, *.safetensors)
    ├── 미디어 (*.mp4, *.mp3, *.wav, *.mov)
    └── 압축 (*.zip, *.tar.gz, *.rar)
```

**`.hf-sync.json`** 파일로 Git 커밋과 HF 커밋을 매핑하여 완전한 버전 동기화.

## Hugging Face 저장소 정보

- **URL**: https://huggingface.co/datasets/j00n98/Claude-Code-Storage
- **계정**: `j00n98`

## 초기 설정 워크플로우

### 1단계: Git 초기화

```bash
# .git 존재 여부 확인
ls -la | grep .git

# 없으면 초기화
git init
```

### 2단계: .gitignore 생성 (비텍스트 파일 모두 제외)

```gitignore
# macOS
.DS_Store
._*

# ========================================
# 비텍스트 파일 - Hugging Face에서 관리
# ========================================

# 이미지
*.jpg
*.jpeg
*.JPG
*.JPEG
*.png
*.PNG
*.gif
*.GIF
*.webp
*.svg
*.ico
*.bmp
*.tiff
*.heic
*.heif

# 문서
*.pdf
*.PDF
*.docx
*.doc
*.pptx
*.ppt
*.xlsx
*.xls
*.hwp

# 데이터
*.csv
*.pkl
*.pickle
*.h5
*.hdf5
*.parquet
*.feather
*.arrow
*.npy
*.npz

# ML 모델
*.pt
*.pth
*.onnx
*.safetensors
*.bin
*.model
*.weights

# 미디어
*.mp4
*.mp3
*.wav
*.mov
*.avi
*.mkv
*.flac
*.m4a

# 압축
*.zip
*.tar
*.tar.gz
*.tgz
*.rar
*.7z

# 환경/캐시
.env
__pycache__/
*.pyc
node_modules/
.venv/
```

### 3단계: 동기화 설정 파일 생성

프로젝트 루트에 `.hf-sync.json` 생성:

```json
{
  "project_name": "<프로젝트명>",
  "hf_repo": "j00n98/Claude-Code-Storage",
  "hf_path": "<프로젝트명>",
  "commits": []
}
```

### 4단계: 비텍스트 파일 HF 업로드 + 초기 커밋

```python
import json
import subprocess
import os
from huggingface_hub import HfApi

api = HfApi()
project_name = "<프로젝트명>"

# 1. 비텍스트 파일들을 임시 폴더에 모으기
# (또는 프로젝트 전체를 업로드하고 HF에서 텍스트 파일 제외)

# 2. HF 업로드
commit_info = api.upload_folder(
    folder_path=".",
    repo_id="j00n98/Claude-Code-Storage",
    repo_type="dataset",
    path_in_repo=project_name,
    commit_message="chore: Initial commit",
    ignore_patterns=["*.txt", "*.md", "*.py", "*.js", "*.ts", "*.json", "*.yaml", "*.yml", "*.html", "*.css", "*.sh", ".git*", ".hf-sync.json"]
)

# 3. 로컬 Git 커밋 (텍스트 파일만)
subprocess.run(["git", "add", "."])
subprocess.run(["git", "commit", "-m", "chore: Initial commit\n\nCo-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"])

# 4. 동기화 매핑 저장
git_hash = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()[:7]
hf_hash = commit_info.oid

with open(".hf-sync.json", "r+") as f:
    sync = json.load(f)
    sync["commits"].append({
        "git": git_hash,
        "hf": hf_hash,
        "message": "chore: Initial commit"
    })
    f.seek(0)
    json.dump(sync, f, indent=2, ensure_ascii=False)
    f.truncate()

# 5. 동기화 파일 커밋
subprocess.run(["git", "add", ".hf-sync.json"])
subprocess.run(["git", "commit", "--amend", "--no-edit"])
```

## 작업 완료 시 커밋 (동기화)

의미 있는 작업 완료 시:

```python
import json
import subprocess
import glob
from huggingface_hub import HfApi

api = HfApi()
commit_title = "<타입>: <설명>"

# 1. 비텍스트 파일 목록 확인
non_text_files = []
for ext in ["jpg", "JPG", "jpeg", "png", "gif", "pdf", "docx", "xlsx", "pptx", "csv", "pkl", "mp4", "mp3", "zip"]:
    non_text_files.extend(glob.glob(f"**/*.{ext}", recursive=True))

# 2. 비텍스트 파일이 있으면 HF 업로드
hf_hash = None
hf_files_info = ""
if non_text_files:
    commit_info = api.upload_folder(
        folder_path=".",
        repo_id="j00n98/Claude-Code-Storage",
        repo_type="dataset",
        path_in_repo="<프로젝트명>",
        commit_message=commit_title,
        ignore_patterns=["*.txt", "*.md", "*.py", "*.js", "*.ts", "*.json", "*.yaml", "*.yml", "*.html", "*.css", "*.sh", ".git*", ".hf-sync.json"]
    )
    hf_hash = commit_info.oid
    hf_files_info = f"\n\n[HF Sync] {', '.join(non_text_files)}\nHF commit: {hf_hash[:7]}"

# 3. 로컬 Git 커밋 (HF 업로드 내용 포함)
full_commit_message = f"{commit_title}{hf_files_info}\n\nCo-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
subprocess.run(["git", "add", "."])
subprocess.run(["git", "commit", "-m", full_commit_message])

# 4. 동기화 매핑 저장
git_hash = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()[:7]

with open(".hf-sync.json", "r+") as f:
    sync = json.load(f)
    sync["commits"].append({
        "git": git_hash,
        "hf": hf_hash,
        "message": commit_title
    })
    f.seek(0)
    json.dump(sync, f, indent=2, ensure_ascii=False)
    f.truncate()

# 5. 동기화 파일 커밋
subprocess.run(["git", "add", ".hf-sync.json"])
subprocess.run(["git", "commit", "--amend", "--no-edit"])
```

### 커밋 메시지 형식

```
<타입>: <설명>

[HF Sync] 파일1.jpg, 파일2.png, 파일3.pdf
HF commit: abc1234

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
```

**예시:**
```
feat: 7월, 8월, 9월 프롬프트 텍스트 추가

[HF Sync] 7월.JPG, 8월.JPG, 9월.JPG
HF commit: 4335bb6

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
```

### 커밋 타입

| 타입 | 설명 |
|------|------|
| `feat` | 새로운 기능 추가 |
| `fix` | 버그 수정 |
| `refactor` | 코드 리팩토링 |
| `docs` | 문서 수정 |
| `chore` | 기타 작업 (설정, 정리 등) |
| `data` | 데이터/에셋 파일 추가/수정 |

## 버전 되돌리기 (동기화)

### 히스토리 확인

```bash
# Git 커밋 목록
git log --oneline

# HF 매핑 확인
cat .hf-sync.json | python3 -c "import sys,json; [print(f\"{c['git']} → HF:{c['hf'][:7] if c['hf'] else 'None':>7} | {c['message']}\") for c in json.load(sys.stdin)['commits']]"
```

### 특정 버전으로 되돌리기

```python
import json
import subprocess
from huggingface_hub import snapshot_download

target_git_hash = "<되돌릴_커밋_해시>"

# 1. Git 되돌리기 (텍스트 파일)
subprocess.run(["git", "checkout", target_git_hash, "--", "."])

# 2. 동기화 파일에서 해당 HF 버전 찾기
with open(".hf-sync.json") as f:
    sync = json.load(f)

hf_hash = None
for commit in sync["commits"]:
    if commit["git"].startswith(target_git_hash):
        hf_hash = commit["hf"]
        break

# 3. HF에서 해당 버전 비텍스트 파일 다운로드
if hf_hash:
    snapshot_download(
        repo_id="j00n98/Claude-Code-Storage",
        repo_type="dataset",
        revision=hf_hash,
        allow_patterns=f"{sync['project_name']}/*",
        local_dir="."
    )
    print(f"비텍스트 파일도 {hf_hash[:7]} 버전으로 복원됨")
else:
    print("해당 커밋에서 비텍스트 파일 변경 없음")
```

## Git에서 관리하는 파일 (텍스트)

| 확장자 | 설명 |
|--------|------|
| `.txt`, `.md` | 텍스트, 마크다운 |
| `.py`, `.js`, `.ts` | 코드 |
| `.json`, `.yaml`, `.yml` | 설정/데이터 (텍스트) |
| `.html`, `.css` | 웹 |
| `.sh`, `.bash` | 스크립트 |
| `.gitignore`, `.env.example` | 설정 |

## HF에서 관리하는 파일 (비텍스트)

| 카테고리 | 확장자 |
|----------|--------|
| 이미지 | jpg, jpeg, png, gif, webp, svg, ico, bmp, tiff, heic |
| 문서 | pdf, docx, pptx, xlsx, hwp |
| 데이터 | csv, pkl, h5, parquet, npy |
| 모델 | pt, pth, onnx, safetensors |
| 미디어 | mp4, mp3, wav, mov |
| 압축 | zip, tar.gz, rar |
