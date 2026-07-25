#!/usr/bin/env python3
"""지시 계층 감사 (AKM P1 개선, 2026-07-19)
- 어댑터 드리프트: GEMINI.md/AGENTS.md의 '최종 동기화' 날짜 vs CLAUDE.md 수정일
- 중복 자산: ~/.claude/commands 내 SHA-256 동일 파일, 커맨드↔스킬 이름 충돌
- /weekly-review에서 호출된다. 문제 있으면 exit 1.
"""
import hashlib, os, re, sys, datetime

HOME = os.path.expanduser('~')
issues = 0

# 1) 어댑터 드리프트
claude_md = os.path.join(HOME, '.claude/CLAUDE.md')
claude_mtime = datetime.date.fromtimestamp(os.path.getmtime(claude_md))
for adapter in [os.path.join(HOME, '.gemini/GEMINI.md'), os.path.join(HOME, '.agents/AGENTS.md')]:
    if not os.path.exists(adapter):
        print(f'어댑터 없음: {adapter}'); issues += 1; continue
    text = open(adapter, encoding='utf-8').read()
    m = re.search(r'최종 동기화:\s*(\d{4}-\d{2}-\d{2})', text)
    if not m:
        print(f'동기화 날짜 표기 없음: {adapter}'); issues += 1; continue
    sync = datetime.date.fromisoformat(m.group(1))
    lag = (claude_mtime - sync).days
    if lag > 30:
        print(f'드리프트: {os.path.basename(adapter)} 동기화 {sync} ← CLAUDE.md 수정 {claude_mtime} ({lag}일 경과)')
        issues += 1

# 2) commands 내 SHA-256 동일 중복
cmd_dir = os.path.join(HOME, '.claude/commands')
hashes = {}
for f in sorted(os.listdir(cmd_dir)):
    p = os.path.join(cmd_dir, f)
    if not f.endswith('.md'):
        continue
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    hashes.setdefault(h, []).append(f)
for h, files in hashes.items():
    if len(files) > 1:
        print(f'중복 커맨드(SHA 동일): {", ".join(files)}'); issues += 1

# 3) 커맨드 ↔ 스킬 이름 충돌 (같은 이름이 양쪽에 있으면 라우팅 혼선)
skills = {d for d in os.listdir(os.path.join(HOME, '.claude/skills'))
          if os.path.isdir(os.path.join(HOME, '.claude/skills', d))}
for f in os.listdir(cmd_dir):
    name = f[:-3] if f.endswith('.md') else f
    if name in skills:
        print(f'이름 충돌: 커맨드 {f} ↔ 스킬 {name}/'); issues += 1

import time
def journal(line):
    try:
        with open(os.path.expanduser('~/.claude/audit-journal.md'),'a',encoding='utf-8') as f:
            f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} instruction-audit: {line}\n")
    except OSError: pass

if issues == 0:
    print('지시 감사 OK — 드리프트/중복/충돌 0건')
    journal('OK — 0건')
    sys.exit(0)
print(f'\n총 {issues}건 — 어댑터 재동기화 또는 자산 정리 필요')
journal(f'위반 {issues}건')
sys.exit(1)
