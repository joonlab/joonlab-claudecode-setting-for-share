#!/usr/bin/env python3
"""스킬 사용 통계 (AKM H2 4점 씨앗, 2026-07-19)
최근 30일 세션 트랜스크립트에서 Skill 호출을 집계해 사용 빈도와 미사용 스킬을 보고한다.
/weekly-review에서 호출 — 통합·폐기 후보 판단의 관찰 데이터. 결과는 감사 저널에 1줄 적재.
"""
import collections, os, re, subprocess, time

HOME = os.path.expanduser('~')
PROJ = os.path.join(HOME, '.claude/projects')
SKILLS = os.path.join(HOME, '.claude/skills')

# 최근 30일 jsonl에서 "skill":"이름" 패턴만 추출 (grep — 파이썬 파싱보다 수십 배 빠름)
files = subprocess.run(['find', PROJ, '-name', '*.jsonl', '-mtime', '-30'],
                       capture_output=True, text=True).stdout.split()
counter = collections.Counter()
CHUNK = 200
for i in range(0, len(files), CHUNK):
    out = subprocess.run(['grep', '-hoE', '"skill"\\s*:\\s*"[^"]+"'] + files[i:i + CHUNK],
                         capture_output=True, text=True).stdout
    for m in re.finditer(r'"skill"\s*:\s*"([^"]+)"', out):
        counter[m.group(1)] += 1

installed = sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))
used = {k for k in counter}
unused = [s for s in installed if s not in used]

print(f'최근 30일 스킬 호출: {sum(counter.values())}회 · 사용 스킬 {len(used)}종 / 설치 {len(installed)}종')
print('\n상위 15:')
for name, n in counter.most_common(15):
    print(f'  {n:4d}  {name}')
print(f'\n30일 미사용 스킬: {len(unused)}종 (통합·폐기 검토 후보)')
for s in unused[:40]:
    print(f'  - {s}')
if len(unused) > 40:
    print(f'  … 외 {len(unused)-40}종')

try:
    with open(os.path.join(HOME, '.claude/audit-journal.md'), 'a', encoding='utf-8') as f:
        f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} skill-usage: 30일 {sum(counter.values())}회 · "
                f"사용 {len(used)}/{len(installed)}종 · 미사용 {len(unused)}종\n")
except OSError:
    pass
