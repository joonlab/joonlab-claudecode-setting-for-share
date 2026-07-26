#!/usr/bin/env python3
# 노트 폴더(마크다운 모음)의 무결성 점검 — 미등재 문서·끊어진 링크·명명/frontmatter 위반 탐지.
# 폴더 지정:  NOTES_DIR=~/my-notes python3 note-lint.py
"""노트 폴더 무결성 점검 (5, 2026-07-18 / frontmatter 강제 2026-07-19)
- llms.txt 미등재 파일 / 등재됐지만 없는 파일(dangling) / 폴더별 명명규칙 위반 탐지
- frontmatter 강제: 전 문서 created/updated(YYYY-MM-DD) 필수, 2026-07-19 이후 신규 문서는 source도 필수
- 한글 NFC/NFD 정규화 후 비교 (macOS 필수)
- 종료 코드: 문제 있으면 1, 없으면 0. /weekly-review·note-save에서 호출. 결과는 감사 저널에 1줄 적재.
"""
import datetime, os, re, sys, time, unicodedata

# 내 노트 폴더. NOTES_DIR 환경변수로 덮어쓸 수 있습니다.
BASE = os.path.expanduser(os.environ.get('NOTES_DIR', '~/notes'))
JOURNAL = os.path.expanduser('~/.claude/audit-journal.md')
FM_RE = re.compile(r'^---\n(.*?)\n---\n', re.S)
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
SOURCE_REQUIRED_FROM = datetime.date(2026, 7, 19)

# 폴더별 파일 명명 규칙 (각 llms.txt 문서화 기준)
RULES = {
    '11_Modules':        re.compile(r'^[a-z0-9]+_.+_[a-z0-9\-]+\.md$'),   # 분류_기능_언어.md
    '12_Research':       re.compile(r'^.+_\d{6}\.md$'),                    # 주제_키워드_YYMMDD.md
    '13_Troubleshooting':re.compile(r'^.+_\d{6}\.md$'),
    '14_Specs':          re.compile(r'^.+_\d{6}\.md$'),
    '15_Reviews':        re.compile(r'^weekly_\d{4}-W\d{2}_\d{6}\.md$'),   # weekly_YYYY-Wnn_YYMMDD.md
}

def nfc(s): return unicodedata.normalize('NFC', s)

def check_frontmatter(path):
    try:
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError as e:
        return f'열기 실패: {e}'
    m = FM_RE.match(text)
    if not m:
        return 'frontmatter 없음'
    fields = dict(re.findall(r'^(\w+):\s*(.*)$', m.group(1), re.M))
    for k in ('created', 'updated'):
        if k not in fields or not DATE_RE.match(fields[k].strip()):
            return f'{k}: 누락/형식 오류'
    if datetime.date.fromisoformat(fields['created'].strip()) >= SOURCE_REQUIRED_FROM and 'source' not in fields:
        return '신규 문서 source: 누락'
    return None

def journal(line):
    try:
        with open(JOURNAL, 'a', encoding='utf-8') as f:
            f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} note-lint: {line}\n")
    except OSError:
        pass

issues = 0
for folder, name_re in RULES.items():
    d = os.path.join(BASE, folder)
    if not os.path.isdir(d):
        continue
    files = {nfc(f) for f in os.listdir(d) if f.endswith('.md')}
    llms_path = os.path.join(d, 'llms.txt')
    llms = nfc(open(llms_path, encoding='utf-8').read()) if os.path.exists(llms_path) else ''
    registered = {nfc(m) for m in re.findall(r'\|\s*([^|]+?\.md)\s*\|', llms)}

    missing  = sorted(files - registered)
    dangling = sorted(registered - files)
    badname  = sorted(f for f in files if not name_re.match(f))
    badfm    = []
    for f in sorted(files):
        err = check_frontmatter(os.path.join(d, f))
        if err:
            badfm.append(f'{f} — {err}')

    if missing or dangling or badname or badfm:
        print(f'\n[{folder}]')
        for m in missing:  print(f'  미등재: {m}')
        for g in dangling: print(f'  dangling(파일 없음): {g}')
        for b in badname:  print(f'  명명규칙 위반: {b}')
        for b in badfm:    print(f'  frontmatter: {b}')
        issues += len(missing) + len(dangling) + len(badname) + len(badfm)

if issues == 0:
    print('note-lint OK — 미등재/댕글링/명명/frontmatter 위반 0건')
    journal('OK — 위반 0건')
    sys.exit(0)
print(f'\n총 {issues}건 — llms.txt 갱신·파일명·frontmatter 수정 필요')
journal(f'위반 {issues}건')
sys.exit(1)
