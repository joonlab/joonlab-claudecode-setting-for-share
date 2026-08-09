# 세션 경로 마이그레이션 — macOS 한글 폴더 NFC/NFD

> CLAUDE.md "경로 변경 알림 처리"에서 분리(2026-08-02).
> **언제 읽나**: 폴더를 옮기거나 이름을 바꾼 뒤 `claude -r` 이 "No conversation found…" 를 낼 때,
> 또는 사용자가 "A에서 B로 경로 업데이트 됨"이라고 알려줬을 때.
> ⚠️ migrate 스크립트는 한글 경로에서 NFD 폴더명을 산출해 resume 을 깨뜨릴 수 있다.
> **--apply 전에 반드시 dry-run 으로 목적지 폴더명을 눈으로 확인할 것.**

### ⚠️ macOS 한글 폴더명 + NFC/NFD 주의사항

macOS에서 한글 폴더명은 **유니코드 정규화** 이슈가 있음:
- 화면에 보이는 것: NFC (조합형, 예: `프로젝트` = 3글자)
- 실제 물리 경로: NFD (분해형, 한 글자가 자모 단위로 분해)

**Claude Code의 프로젝트 폴더 인코딩 방식** (소스 코드 확인 완료):
```javascript
// cli.js 내부 로직
originalCwd = fs.realpathSync(cwd).normalize("NFC");  // ← NFC 정규화!
projectDir = originalCwd.replace(/[^a-zA-Z0-9]/g, '-');
```
- Claude Code는 **NFC로 정규화한 후** `[^a-zA-Z0-9] → -`로 인코딩
- 한글 경로의 NFC 인코딩과 NFD 인코딩은 대시 개수가 다름
  - NFC: `프로젝트` → `---------` (대시 수 적음)
  - NFD: `프로젝트` → `------------------` (대시 수 많음)

**핵심 문제**: 과거 Claude Code 버전에서 NFD로 생성된 프로젝트 폴더는 현재 NFC 기반 Claude Code에서 찾지 못함

### 폴더 이름 변경(rename) 시 세션 마이그레이션 절차

폴더를 이동이 아닌 **이름 변경(rename)**한 경우, migrate 스크립트로는 해결되지 않을 수 있음.
아래 수동 절차를 따른다:

#### Step 1. Claude Code가 기대하는 프로젝트 폴더명 확인
```bash
cd "<새 경로>" && node -e "
const fs = require('fs'), p = require('path');
const cwd = fs.realpathSync(process.cwd()).normalize('NFC');
const encoded = cwd.replace(/[^a-zA-Z0-9]/g, '-');
const dir = p.join(process.env.HOME, '.claude/projects', encoded);
console.log('Expected:', encoded);
console.log('Exists:', fs.existsSync(dir));
"
```

#### Step 2. 기존 프로젝트 폴더 찾기
```bash
ls -d ~/.claude/projects/*<키워드>* 2>/dev/null
```

#### Step 3. 프로젝트 폴더 이름 변경 (NFD→NFC 또는 경로 변경 반영)
```bash
mv ~/.claude/projects/<기존-NFD-인코딩-폴더> ~/.claude/projects/<새-NFC-인코딩-폴더>
```

#### Step 4. 세션 파일 내 cwd 필드 업데이트
세션 .jsonl 파일 내부의 `cwd` 필드가 이전 경로를 가리키므로 업데이트 필요:
```python
# NFC 정규화로 비교해야 함 (파일 내 cwd가 혼합 인코딩일 수 있음)
import unicodedata
cwd_nfc = unicodedata.normalize('NFC', data['cwd'])
if cwd_nfc == old_path_nfc:
    data['cwd'] = new_path
```
**주의**: 단순 문자열 비교로는 NFC/NFD 혼합 인코딩을 매칭할 수 없으므로 반드시 `unicodedata.normalize('NFC', ...)` 사용

#### Step 5. sessions-index.json 업데이트
```bash
python3 ~/.claude/update-index.py
```
필요시 index의 `project`, `projectFolder` 필드도 수동 업데이트

#### Step 6. 검증
```bash
cd "<새 경로>" && claude -r <세션ID> --dangerously-skip-permissions --print "ping"
```

### 일반 검증 방법 (이동/rename 공통)

```bash
# 1. Claude Code가 기대하는 프로젝트 폴더 존재 확인 (NFC 기준!)
cd "<새 경로>" && node -e "
const fs=require('fs'), p=require('path');
const cwd=fs.realpathSync(process.cwd()).normalize('NFC');
const dir=p.join(process.env.HOME,'.claude/projects',cwd.replace(/[^a-zA-Z0-9]/g,'-'));
console.log('dir:', dir);
console.log('exists:', fs.existsSync(dir));
"

# 2. 실제 resume 테스트 (가장 확실)
cd "<새 경로>" && claude -r <세션ID> --dangerously-skip-permissions --print "ping"
```

"No conversation found…" 발생 시:
1. Step 1로 Claude Code가 기대하는 NFC 인코딩 폴더명 확인
2. `~/.claude/projects/`에서 유사 폴더명 검색 (NFD 인코딩 폴더가 남아있을 수 있음)
3. NFD 폴더 → NFC 폴더로 rename
4. 세션 .jsonl 내 `cwd` 필드 업데이트 (NFC normalize 비교 필수)
