#!/usr/bin/env python3
"""자동 메모리 무결성 점검 — note-lint.py 의 메모리 판(2026-08-02 신설).

왜 필요했나
----------
`note-lint.py` 는 노트 폴더만 본다. 그런데 세션마다 실제로 컨텍스트에 실리는 것은
`~/.claude/projects/<proj>/memory/` 다. **이 층은 어떤 검증기도 보고 있지 않았다.**
신설 시점 실측: wikilink 204개 중 **dangling 52종**, MEMORY.md **미등재 4건**.

미등재가 왜 심각한가: 세션에 로드되는 것은 MEMORY.md 인덱스다. 파일이 있어도 인덱스에
없으면 **회상되지 않는다** — 저장했다고 믿는데 없는 것과 같다. 조용한 0 이다.

무엇을 보나
----------
  ① MEMORY.md 미등재      파일은 있는데 인덱스에 없음  → 사실상 존재하지 않는 메모리
  ② MEMORY.md 유령 링크   인덱스가 가리키는 파일이 없음
  ③ dangling wikilink     세 갈래로 나눠 보고한다:
       (a) 명명 표류  — 하이픈/밑줄만 다르고 같은 노트를 가리킴  → 기계적으로 고칠 수 있다
       (b) 외부 참조  — 노트 폴더 문서 등 메모리 밖을 가리킴    → 링크가 아니라 경로여야 한다
       (그 외는 해석 성공)
     (a) 와 (b) 를 한 숫자로 뭉치면 "52개 깨짐"으로 보이지만, 실제로 고쳐야 할 것과
     표기만 바꾸면 될 것은 성격이 전혀 다르다. 뭉뚱그린 숫자는 행동을 못 만든다.

     ★해석 대상은 **파일명 stem 과 frontmatter name 둘 다**다. 규격상 [[x]] 는 상대 노트의
       name 슬러그를 가리키는데, 이 볼트는 name 이 파일명과 다른 노트가 많다
       (예: project_bory_ai_clone.md 의 name 은 bory-ai-clone). 파일명만으로 판정하면
       **이미 유효한 링크를 깨진 것으로 보고, 고치겠다며 망가뜨린다.**
  ④ frontmatter           name/description/metadata.type 필수. name 이 비었거나 파일명과
                          완전히 무관하면(예: name: oom) 보고만 한다 — 정본을 파일명으로
                          통일할지는 링크를 함께 바꿔야 하는 결정이라 사람이 판단한다.
  ⑤ NFC                   파일명이 NFD 면 위반(macOS — pkm-lint 와 동일 규약)

사용
----
    python3 ~/.claude/scripts/memory-lint.py            # 점검만
    python3 ~/.claude/scripts/memory-lint.py --fix      # ①과 ③(a)만 자동 수정
    python3 ~/.claude/scripts/memory-lint.py --json     # 기계 판독용

종료 코드: 문제 있으면 1, 없으면 0.
--fix 가 건드리지 않는 것: ③(b) 외부 참조와 ④ frontmatter 내용 — 사람이 판단할 일이다.
"""
import argparse
import json
import os
import re
import sys
import time
import unicodedata

# 메모리는 "세션이 실행된 폴더"별로 나뉜다. 폴더명은 그 경로를 NFC 정규화한 뒤
# 영숫자가 아닌 문자를 '-' 로 바꾼 것이라 환경마다 다르다 → 런타임에 계산한다.
# 홈이 아닌 곳의 메모리를 보려면 MEMORY_DIR 로 직접 지정한다.
_home_encoded = re.sub(r"[^a-zA-Z0-9]", "-",
                       unicodedata.normalize("NFC", os.path.expanduser("~")))
MEM = os.environ.get(
    "MEMORY_DIR",
    os.path.expanduser(f"~/.claude/projects/{_home_encoded}/memory"))
INDEX = "MEMORY.md"

# 이 디렉토리에 있지만 메모리가 아닌 것. 검사 대상에서 뺀다.
#   영구 오탐을 남겨두면 "1건 남음"이 상수가 되고, 그러면 출력 전체를 안 보게 된다.
#   (경보가 소음이 되면 무시된다 — 새 항목을 넣을 때는 반드시 사유를 적을 것.)
NON_MEMORY = {
    "cockpit_ledger.md",   # 관제탑(Cockpit)이 자동 적재하는 판단원장 미러. SSOT 는 cockpit SQLite.
}
JOURNAL = os.path.expanduser("~/.claude/audit-journal.md")

FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)
LINK_RE = re.compile(r"\[\[([^\]|#]+)")
IDX_LINK_RE = re.compile(r"\]\(([^)]+\.md)\)")
VALID_TYPES = {"user", "feedback", "project", "reference"}


def nfc(s):
    return unicodedata.normalize("NFC", s)


def slug(s):
    """명명 표류 비교용 정규화 — 하이픈/밑줄/대소문자 차이를 지운다."""
    return re.sub(r"[-_\s]+", "_", s.strip().lower())


def fm_fields(path):
    try:
        m = FM_RE.match(open(path, encoding="utf-8", errors="replace").read())
    except OSError:
        return None
    if not m:
        return None
    return dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M)), m.group(1)


def load():
    """(files, aliases) — aliases 는 '이 링크 이름이면 이 파일' 사전.

    파일명 stem 과 frontmatter name 을 **둘 다** 링크 이름으로 인정한다. 근거는 도크스트링 ③.
    """
    files = sorted(f for f in os.listdir(MEM)
                   if f.endswith(".md") and f != INDEX and f not in NON_MEMORY)
    aliases = {}
    for f in files:
        stem = os.path.splitext(nfc(f))[0]
        aliases[stem] = stem                       # 표준형 = 파일명 stem
        got = fm_fields(os.path.join(MEM, f))
        if got:
            nm = nfc((got[0].get("name") or "").strip().strip('"'))
            if nm:
                aliases.setdefault(nm, stem)
    return files, aliases


def scan():
    files, aliases = load()
    by_slug = {}
    for alias, stem in aliases.items():
        by_slug.setdefault(slug(alias), set()).add(stem)

    idx_text = open(os.path.join(MEM, INDEX), encoding="utf-8").read()
    indexed = {nfc(x) for x in IDX_LINK_RE.findall(idx_text)}
    actual = {nfc(f) for f in files}

    r = {
        "unindexed": sorted(actual - indexed),        # ① 파일은 있는데 인덱스에 없음
        "ghost_index": sorted(indexed - actual),      # ② 인덱스가 가리키는 파일이 없음
        "drift": [],                                  # ③(a) 명명 표류 — 고칠 수 있다
        "external": [],                               # ③(b) 메모리 밖 참조
        "frontmatter": [],                            # ④ 진짜 결손
        "alias_names": [],                            # ④' name != 파일명 (위반 아님, 별칭)
        "nfd": sorted(f for f in files if f != nfc(f)),  # ⑤
        "links_total": 0,
    }

    for f in files:
        path = os.path.join(MEM, f)
        text = open(path, encoding="utf-8", errors="replace").read()

        got = fm_fields(path)
        if not got:
            r["frontmatter"].append((f, "frontmatter 없음"))
        else:
            fields, fm = got
            stem = os.path.splitext(nfc(f))[0]
            nm = (fields.get("name") or "").strip().strip('"')
            if not nm:
                r["frontmatter"].append((f, "name 비어 있음"))
            elif slug(nm) != slug(stem):
                # 위반이 아니라 '별칭'이다. 다만 [[stem]] 과 [[name]] 이 공존하게 되므로 기록한다.
                r["alias_names"].append((f, nm))
            if not fields.get("description", "").strip():
                r["frontmatter"].append((f, "description 누락 — 회상 판정에 쓰인다"))
            # type 은 두 방언이 공존한다: 최상위 `type:`(19개) 와 `metadata.type`(86개).
            # 한쪽만 인정하면 멀쩡한 19개가 '누락'으로 찍힌다 — 실제로 초판이 그랬다.
            tm = re.search(r"^\s*type:\s*(\S+)", fm, re.M)
            if not tm:
                r["frontmatter"].append((f, "type 누락 (최상위 type: 또는 metadata.type)"))
            elif tm.group(1).strip('"') not in VALID_TYPES:
                r["frontmatter"].append((f, f"type 이상: {tm.group(1)}"))

        for raw in LINK_RE.findall(text):
            target = nfc(raw.strip())
            r["links_total"] += 1
            if target in aliases:                       # 파일명 또는 name 으로 해석됨
                continue
            cand = by_slug.get(slug(target))
            if cand and len(cand) == 1:                 # 하이픈/밑줄만 다른 경우
                r["drift"].append((f, target, next(iter(cand))))
            else:
                r["external"].append((f, target))
    return r


def fix(r):
    """①과 ③(a)만 고친다. 되돌릴 수 있는 것, 판단이 필요 없는 것에 한정."""
    done = []

    # ③(a) 명명 표류 — 파일 안의 [[하이픈판]] → [[밑줄판]]
    per_file = {}
    for src, bad, good in r["drift"]:
        per_file.setdefault(src, set()).add((bad, good))
    for src, pairs in per_file.items():
        path = os.path.join(MEM, src)
        text = open(path, encoding="utf-8").read()
        before = text
        for bad, good in pairs:
            text = text.replace(f"[[{bad}]]", f"[[{good}]]")
            text = text.replace(f"[[{bad}|", f"[[{good}|")
        if text != before:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp, path)
            done.append(f"링크 교정 {src} ({len(pairs)}건)")

    # ① 미등재 — MEMORY.md 맨 끝 '## 미분류' 절에 추가한다.
    #   기존 절 안으로 밀어 넣지 않는다. 어느 절이 맞는지는 사람이 안다.
    #   ★frontmatter 없는 파일은 등재하지 않는다. 이 디렉토리에는 메모리가 아닌 것도 있다
    #     (cockpit_ledger.md = 관제탑이 자동 적재하는 판단원장 미러). 그런 걸 인덱스에 올리면
    #     매 세션 컨텍스트에 무관한 로그가 실린다.
    todo = [f for f in r["unindexed"] if fm_fields(os.path.join(MEM, f))]
    if todo:
        ip = os.path.join(MEM, INDEX)
        text = open(ip, encoding="utf-8").read()
        lines = []
        for f in todo:
            got = fm_fields(os.path.join(MEM, f))
            title = (got[0].get("description") or f).strip().strip('"') if got else f
            lines.append(f"- [{os.path.splitext(f)[0]}]({f}) — {title}")
        header = "\n## 미분류 (memory-lint 자동 등재 — 적절한 절로 옮길 것)\n"
        if header.strip() not in text:
            text = text.rstrip() + "\n" + header
        text = text.rstrip() + "\n" + "\n".join(lines) + "\n"
        tmp = ip + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, ip)
        done.append(f"MEMORY.md 등재 {len(r['unindexed'])}건")
    return done


def journal(line):
    try:
        with open(JOURNAL, "a", encoding="utf-8") as f:
            f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} memory-lint: {line}\n")
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not os.path.isdir(MEM):
        print(f"메모리 디렉토리 없음: {MEM}", file=sys.stderr)
        return 1

    r = scan()
    if a.fix:
        for d in fix(r):
            print(f"  fixed: {d}")
        r = scan()

    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 1 if any(r[k] for k in ("unindexed", "ghost_index", "drift", "frontmatter", "nfd")) else 0

    files, _ = load()
    print(f"메모리 {len(files)}개 · wikilink {r['links_total']}개")
    n = 0
    for label, items in (
        ("MEMORY.md 미등재 (세션에 안 실림)", r["unindexed"]),
        ("인덱스 유령 링크 (파일 없음)",      r["ghost_index"]),
        ("파일명 NFD (NFC 여야 함)",          r["nfd"]),
    ):
        if items:
            n += len(items)
            print(f"\n✗ {label}: {len(items)}건")
            for x in items[:20]:
                print(f"    {x}")
    if r["drift"]:
        n += len(r["drift"])
        print(f"\n✗ 명명 표류 wikilink (--fix 로 교정 가능): {len(r['drift'])}건")
        for src, bad, good in r["drift"][:20]:
            print(f"    {src}: [[{bad}]] → [[{good}]]")
    if r["frontmatter"]:
        n += len(r["frontmatter"])
        print(f"\n✗ frontmatter: {len(r['frontmatter'])}건")
        for f, why in r["frontmatter"][:20]:
            print(f"    {f}: {why}")
    # 아래 둘은 위반이 아니다 — 종료 코드에 넣지 않는다.
    if r["external"]:
        print(f"\n· 메모리 밖 참조 wikilink: {len(r['external'])}건 (위반 아님 — 경로 표기 권장)")
        for f, t in r["external"][:8]:
            print(f"    {f}: [[{t}]]")
        if len(r["external"]) > 8:
            print(f"    … 외 {len(r['external']) - 8}건")
    if r["alias_names"]:
        print(f"\n· frontmatter name != 파일명: {len(r['alias_names'])}건 "
              f"(별칭으로 인정 — [[파일명]] 과 [[name]] 이 둘 다 해석된다)")
        for f, nm in r["alias_names"][:5]:
            print(f"    {f}: name={nm}")
        if len(r["alias_names"]) > 5:
            print(f"    … 외 {len(r['alias_names']) - 5}건")

    if n == 0:
        print("\n✅ 이상 없음")
        return 0
    print(f"\n총 {n}건")
    journal(f"{n}건 (미등재 {len(r['unindexed'])} · 표류 {len(r['drift'])} · fm {len(r['frontmatter'])})")
    return 1


if __name__ == "__main__":
    sys.exit(main())
