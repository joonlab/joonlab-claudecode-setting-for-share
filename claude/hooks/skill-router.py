#!/usr/bin/env python3
"""
UserPromptSubmit hook — 스킬 라우터 (skill-forced-eval.sh 후속)

설계 원칙
  1) 후보 '선별'은 훅이 결정론적으로 하고, '판단'만 모델에게 맡긴다.
     (구 훅은 존재하지 않는 <available_skills> 태그를 순회하라고 지시해 실패했다)
  2) 관측한 0과 관측 실패를 절대 섞지 않는다. 항상 스캔 모수를 함께 출력한다.
  3) 인덱싱 불가 영역(하네스 내장 스킬)은 침묵하지 않고 한 줄로 고지한다.
  4) 실패는 fail-open. 인덱스가 깨져도 프롬프트를 막지 않는다.

입력 : stdin JSON {"prompt": "..."}
출력 : stdout (UserPromptSubmit 훅의 stdout은 컨텍스트로 주입된다)
"""
import json
import math
import os
import re
import sys
import time

SKILL_ROOTS = [
    os.path.expanduser("~/.claude/skills"),
    os.path.expanduser("~/.claude/plugins"),
    os.path.join(os.getcwd(), ".claude", "skills"),
]
CACHE = os.path.expanduser("~/.claude/cache/skill-router-index.json")
TOP_N = 5
THRESHOLD = 6.0
INDEX_VERSION = 10

# CLAUDE.md가 '무조건'으로 못박은 도메인. 후보가 아니라 강제 티어로 올린다.
MANDATORY = {
    "gmail": ["메일", "이메일", "gmail", "받은편지함", "답장", "전달", "발송"],
    "browser-automation": ["스크래핑", "크롤링", "사이트", "브라우저", "로그인해", "웹에서", "url", "http"],
    "pkm-save": ["pkm에 저장", "pkm 저장", "지식베이스", "트러블슈팅 기록"],
    "gws-drive": ["구글 드라이브", "google drive", "드라이브 폴더", "드라이브 링크"],
}

STOP = set("""그 저 이 것 수 등 및 를 을 은 는 이 가 에 의 로 도 와 과 해줘 해 하기 좀 대해 대한
the a an and or for to of in on with please can you""".split())


def norm(s):
    return re.sub(r"\s+", "", s.lower())


def tokens(s):
    """한국어는 교착어라 '녹음'과 '녹음을'이 다른 토큰이 된다. 어간 근사로 접두형을 함께 넣어
    색인·질의 양쪽에서 같은 확장을 적용한다(IDF가 흔해진 접두형을 자동으로 깎아준다)."""
    out = set()
    for t in re.findall(r"[가-힣]{2,}|[a-zA-Z][a-zA-Z0-9_.-]{2,}", s.lower()):
        if t in STOP:
            continue
        out.add(t)
        if len(t) >= 3 and re.fullmatch(r"[가-힣]+", t):
            out.add(t[:2])
            if len(t) >= 4:
                out.add(t[:3])
    return out - STOP


def parse_skill(path):
    """SKILL.md frontmatter에서 name + description 추출."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read(20000)
    except OSError:
        return None
    if not raw.startswith("---"):
        return None
    end = raw.find("\n---", 3)
    if end == -1:
        return None
    fm = raw[3:end]
    m = re.search(r"^name:\s*(.+)$", fm, re.M)
    name = m.group(1).strip().strip("\"'") if m else os.path.basename(os.path.dirname(path))
    d = re.search(r"^description:\s*([|>]-?)?\s*(.*)$", fm, re.M)
    if d:
        desc = fm[d.start():]
    else:
        desc = fm
    desc = re.sub(r"^\s*(name|allowed-tools|license|version):.*$", "", desc, flags=re.M)
    # YAML 이중따옴표 스칼라는 내부 인용구가 \" 로 이스케이프된다. 풀지 않으면 트리거가 통째로 죽는다.
    desc = desc.replace('\\"', '"').replace("\\'", "'")
    raw_phrases = re.findall(r"[\"'“”]([^\"'“”\n]{2,40})[\"'“”]", desc)
    mw, sw = set(), set()   # multiword(강한 증거) / single word(등급 보류)
    for p in raw_phrases:
        p = p.strip()
        parts = [x.strip() for x in re.split(r"[/·]", p) if x.strip()]
        # "오늘/이번 주/다음 달 일정" 나열형은 분해하고 뒤쪽 핵심명사를 각 항에 붙여 복원
        tail = parts[-1].split()[-1] if len(parts) > 1 and parts[-1].split() else ""
        for x in [p] + (parts if len(parts) > 1 else []):
            n = norm(x)
            if len(n) < 2:
                continue
            # 복합어 판정은 '그 조각 자체'에 공백이 있는지로만 한다.
            # 나열형("정리/삭제")을 쪼갠 단일어 조각을 복합어로 승격시키면 오탐의 주범이 된다.
            (mw if " " in x.strip() else sw).add(n)
            if tail and not x.endswith(tail):
                t = norm(x + tail)
                if len(t) >= 3:
                    mw.add(t)
    return {
        "name": name,
        "mw": sorted(mw),
        "sw": sorted(sw - mw),
        # ⚠️ 알파벳순 자르기 금지. 한글은 코드포인트가 높아 잘림 대상이 되어
        #    설명이 긴 스킬의 한국어 토큰이 통째로 사라진다(구현 초기 실측 결함).
        "tokens": sorted(tokens(desc)),
    }


def find_skill_files():
    hits, seen = [], set()
    for root in SKILL_ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
            if dirpath.count(os.sep) - root.count(os.sep) > 4:
                dirnames[:] = []
                continue
            if "SKILL.md" in filenames:
                p = os.path.realpath(os.path.join(dirpath, "SKILL.md"))
                if p not in seen:
                    seen.add(p)
                    hits.append(p)
    return hits


def fingerprint(files):
    mt = 0.0
    for f in files:
        try:
            mt = max(mt, os.path.getmtime(f))
        except OSError:
            pass
    return f"{INDEX_VERSION}:{len(files)}:{mt:.0f}"


def load_index():
    """반환: (skills, meta). 실패 시 (None, 사유문자열)"""
    files = find_skill_files()
    if not files:
        return None, "SKILL.md 0개 — 스킬 경로 탐색 실패"
    fp = fingerprint(files)
    try:
        with open(CACHE, "r", encoding="utf-8") as f:
            c = json.load(f)
        if c.get("fp") == fp:
            return (c["skills"], c["idf"]), f"cache/{len(c['skills'])}"
    except (OSError, ValueError, KeyError):
        pass
    skills = [s for s in (parse_skill(p) for p in files) if s and s["name"]]
    # 동명 스킬이 여러 경로에 존재하면(구버전 사본 등) 트리거가 빈약한 쪽이 섞여
    # 후보 자리를 잠식하고 탐지를 놓친다. 이름당 정보량이 가장 많은 판본만 남긴다.
    best = {}
    for s in skills:
        w = len(s["mw"]) * 2 + len(s["sw"]) * 2 + len(s["tokens"])
        if w > best.get(s["name"], (-1, None))[0]:
            best[s["name"]] = (w, s)
    skills = [v[1] for v in best.values()]
    # IDF: 흔한 토큰(파일·작업·데이터)은 변별력이 없고, 드문 토큰(일정·전사·청약)이 신호다
    df = {}
    for s in skills:
        for t in set(s["tokens"]):
            df[t] = df.get(t, 0) + 1
    # ⚠️ min(3.0, log(n/df)*1.2) 형태는 df<=18 구간이 전부 상한에 붙어 IDF가 무력화된다
    #    (219개 코퍼스에서 한국어 내용어 대부분이 이 구간). log(n)으로 정규화해 변별력을 살린다.
    n = max(len(skills), 1)
    ln = math.log(n) or 1.0
    idf = {t: round(max(0.2, 3.0 * math.log(n / d) / ln), 3) for t, d in df.items() if d >= 1}
    # 증거 등급: 복합어 트리거만 단독으로 결정적. 단일어("테스트"·"정리"·"전사")는
    # 그 자체로는 판단 근거가 못 되고 주변 문맥 토큰의 뒷받침을 요구한다.
    for s in skills:
        s["sp"] = s.pop("mw")
        s["mp"] = s.pop("sw")
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        tmp = CACHE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"fp": fp, "skills": skills, "idf": idf}, f)
        os.replace(tmp, CACHE)
    except OSError:
        pass
    return (skills, idf), f"build/{len(skills)}"


def score(prompt, skill, idf):
    """반환 (총점, 자격여부, 근거). 강한 증거 없이 흔한 토큰만으로는 후보가 되지 못한다."""
    p_n, p_t = norm(prompt), tokens(prompt)
    strong, mid, weak, why = 0.0, 0.0, 0.0, []
    for ph in skill["sp"]:                       # 복합어 트리거 = 결정적 증거
        if ph in p_n:
            strong += 10.0
            why.append(f'"{ph}"')
            if len(why) >= 2:
                break
    nm = norm(skill["name"])
    if len(nm) >= 3 and nm in p_n:               # 스킬명 직접 언급 = 결정적
        strong += 8.0
        why.append(skill["name"])
    for ph in skill["mp"]:                       # 단일어 트리거 = 문맥 뒷받침 필요
        if ph in p_n:
            mid = 6.0
            if len(why) < 2:
                why.append(f"'{ph}'")
            break
    ov = p_t & set(skill["tokens"])              # 설명문 토큰 겹침 = 약한 정황
    if ov:
        ranked = sorted(ov, key=lambda t: -idf.get(t, 1.0))
        weak = min(sum(idf.get(t, 1.0) for t in ranked), 8.0)
        if not why:
            why.append("/".join(ranked[:3]))
    ok = strong >= 8.0 or (mid >= 6.0 and weak >= 4.0) or weak >= 10.0
    return strong + mid + weak, ok, why


def main():
    t0 = time.time()
    try:
        prompt = json.load(sys.stdin).get("prompt", "")
    except (ValueError, OSError):
        return  # fail-open: 페이로드 파손 시 조용히 통과
    if not prompt.strip() or prompt.lstrip().startswith("/"):
        return  # 슬래시 커맨드는 사용자가 이미 명시 호출한 것

    loaded, meta = load_index()
    if loaded is None:
        print(f"[스킬 라우터] ⚠️ 인덱스 실패: {meta}. 후보 선별 없이 자체 판단할 것.")
        return
    skills, idf = loaded

    scored = []
    for s in skills:
        sc, ok, why = score(prompt, s, idf)
        if ok:
            scored.append((sc, s["name"], why))
    scored.sort(key=lambda x: (-x[0], x[1]))
    top = scored[:TOP_N]

    must = []
    p_n = norm(prompt)
    for name, keys in MANDATORY.items():
        if any(norm(k) in p_n for k in keys):
            must.append(name)
    top = [t for t in top if t[1] not in must]

    ms = int((time.time() - t0) * 1000)
    lines = []
    if must:
        lines.append("MUST(정책상 강제): " + ", ".join(must) + " → 즉시 Skill() 호출")
    if top:
        lines.append("후보: " + " | ".join(f"{n}[{','.join(w[:2])}]" for _, n, w in top))
    if not must and not top:
        print(f"[스킬 라우터] 후보 0건 (스킬 {len(skills)}개 전수 스캔, {ms}ms). "
              f"단 하네스 내장 스킬은 디스크에 없어 미색인 — 필요하면 직접 판단.")
        return

    print(f"[스킬 라우터] {' / '.join(lines)}")
    print(f"(스킬 {len(skills)}개 스캔 {ms}ms · 하네스 내장 스킬은 미색인이므로 별도 판단)")
    print("→ 위 후보만 `- name — YES/NO — 사유` 한 줄씩 답변에 출력한 뒤, "
          "YES인 것만 Skill() 호출하고 작업 시작. 후보 외 스킬은 나열하지 말 것.")


if __name__ == "__main__":
    main()
