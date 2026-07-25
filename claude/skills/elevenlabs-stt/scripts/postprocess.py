#!/usr/bin/env python3
"""
ElevenLabs STT 후처리 유틸리티 (결정적 부분 담당).

교정의 '판단'은 Claude 서브에이전트가 하지만, 아래처럼 결정적이고 반복적인 작업은
이 스크립트가 맡는다 — 테스트 가능하고, 매번 동일하게 동작하며, LLM 토큰을 아낀다.

Subcommands:
  glossary-apply <file>      용어집의 safe_replace=true 항목을 결정적으로 치환 (알려진 오류 강제 교정/안전망)
  context-hints <rawfile>    전사본에서 용어집 항목이 등장하는지 스캔 → 교정에 넣을 맥락 힌트 JSON 출력
  keyterms                   용어집 canonical들을 keyterms 목록으로 출력 (transcribe.py 업스트림 바이어싱용)
  verify <raw> <corrected>   교정본이 원본의 구조(타임스탬프/화자라벨/분량)를 보존했는지 검증 (환각·누락 방지)
  glossary-add               새 매핑을 glossary.json에 누적 (학습)

각 명령은 사람이 읽을 요약 + (해당 시) machine-readable JSON을 stdout에 출력한다.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GLOSSARY = SKILL_DIR / "assets" / "glossary.json"

# 타임스탬프 [MM:SS] / [HH:MM:SS], 화자 라벨 [speaker_x] 추출용
TS_RE = re.compile(r"\[(?:\d{1,2}:)?\d{1,2}:\d{2}\]")
SPEAKER_RE = re.compile(r"\[speaker_[^\]]+\]", re.IGNORECASE)


def load_glossary(path=None):
    path = Path(path) if path else DEFAULT_GLOSSARY
    if not path.exists():
        return {"version": 1, "entries": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------- #
# glossary-apply
# --------------------------------------------------------------------------- #
def cmd_glossary_apply(args):
    gloss = load_glossary(args.glossary)
    infile = Path(args.file).expanduser().resolve()
    if not infile.exists():
        print(f"Error: 파일 없음: {infile}", file=sys.stderr)
        sys.exit(1)

    text = infile.read_text(encoding="utf-8")
    applied = []

    for entry in gloss.get("entries", []):
        if not entry.get("safe_replace"):
            continue
        canonical = entry["canonical"]
        for variant in entry.get("variants", []):
            if not variant or variant == canonical:
                continue
            count = text.count(variant)
            if count:
                text = text.replace(variant, canonical)
                applied.append({"variant": variant, "canonical": canonical, "count": count})

    out = Path(args.out).expanduser().resolve() if args.out else infile
    out.write_text(text, encoding="utf-8")

    total = sum(a["count"] for a in applied)
    print(f"[glossary-apply] {len(applied)}종 / {total}건 치환 → {out}")
    for a in applied:
        print(f"  '{a['variant']}' → '{a['canonical']}' ({a['count']}건)")
    print(json.dumps({"out": str(out), "applied": applied}, ensure_ascii=False))


# --------------------------------------------------------------------------- #
# context-hints
# --------------------------------------------------------------------------- #
def cmd_context_hints(args):
    """전사본을 스캔해 어떤 용어집 항목/도메인이 관련있는지 알려준다.
    메인 에이전트가 이걸 보고 어떤 memory/project 파일을 서브에이전트에 넘길지 라우팅한다."""
    gloss = load_glossary(args.glossary)
    raw = Path(args.rawfile).expanduser().resolve()
    if not raw.exists():
        print(f"Error: 파일 없음: {raw}", file=sys.stderr)
        sys.exit(1)
    text = raw.read_text(encoding="utf-8")

    matched, hints, domains = [], [], set()
    for entry in gloss.get("entries", []):
        canonical = entry["canonical"]
        hit_variants = [v for v in entry.get("variants", []) if v and v in text]
        canonical_present = canonical in text
        if hit_variants or canonical_present:
            matched.append({
                "canonical": canonical,
                "domain": entry.get("domain", ""),
                "hit_variants": hit_variants,
                "canonical_present": canonical_present,
                "safe_replace": entry.get("safe_replace", False),
                "note": entry.get("note", ""),
            })
            if entry.get("domain"):
                domains.add(entry["domain"])
        # safe_replace=false 항목은 맥락 힌트로 서브에이전트에 항상 전달 후보
        if not entry.get("safe_replace"):
            hints.append({
                "canonical": canonical,
                "variants": entry.get("variants", []),
                "domain": entry.get("domain", ""),
                "note": entry.get("note", ""),
            })

    report = {
        "raw_file": str(raw),
        "word_estimate": len(text.split()),
        "matched_terms": matched,
        "detected_domains": sorted(domains),
        "all_hints": hints,
    }
    print(f"[context-hints] 매칭 용어 {len(matched)}종, 감지 도메인: {', '.join(sorted(domains)) or '(없음)'}")
    print(f"  대략 {report['word_estimate']} 단어. 아래 JSON을 교정 라우팅에 활용.")
    print(json.dumps(report, ensure_ascii=False, indent=2))


# --------------------------------------------------------------------------- #
# keyterms  (업스트림 바이어싱: transcribe.py 로 넘겨 오인식을 원천 차단)
# --------------------------------------------------------------------------- #
def cmd_keyterms(args):
    gloss = load_glossary(args.glossary)
    wanted_domains = None
    if args.domains:
        wanted_domains = {d.strip() for d in args.domains.split(",") if d.strip()}

    terms = []
    for entry in gloss.get("entries", []):
        if wanted_domains and entry.get("domain") not in wanted_domains:
            continue
        terms.append(entry["canonical"])
    if args.extra:
        terms.extend(t.strip() for t in args.extra.split(",") if t.strip())

    # ElevenLabs 제약: 각 keyterm 50자 미만, 정규화 후 5단어 이하, 지원안되는 문자 제거, 최대 1000개
    bad_chars = set("<>{}[]`")
    cleaned, seen = [], set()
    for t in terms:
        t = "".join(c for c in t if c not in bad_chars).strip()
        if not t or len(t) >= 50 or len(t.split()) > 5:
            continue
        if t not in seen:
            seen.add(t)
            cleaned.append(t)
    cleaned = cleaned[:1000]

    if args.out:
        Path(args.out).expanduser().write_text("\n".join(cleaned), encoding="utf-8")
        print(f"[keyterms] {len(cleaned)}개 → {args.out}")
    else:
        for t in cleaned:
            print(t)


# --------------------------------------------------------------------------- #
# verify  (환각/누락/구조훼손 방지 안전장치)
# --------------------------------------------------------------------------- #
def cmd_verify(args):
    raw = Path(args.raw).expanduser().resolve()
    corr = Path(args.corrected).expanduser().resolve()
    for p in (raw, corr):
        if not p.exists():
            print(f"Error: 파일 없음: {p}", file=sys.stderr)
            sys.exit(1)

    rt, ct = raw.read_text(encoding="utf-8"), corr.read_text(encoding="utf-8")
    problems, warnings = [], []

    # 1) 타임스탬프 시퀀스 동일성 — 교정이 시간축을 건드리면 안 됨
    r_ts, c_ts = TS_RE.findall(rt), TS_RE.findall(ct)
    if r_ts != c_ts:
        problems.append(
            f"타임스탬프 시퀀스 불일치 (원본 {len(r_ts)}개 vs 교정 {len(c_ts)}개). "
            "교정본이 세그먼트를 병합/분할/삭제했을 수 있음."
        )

    # 2) 화자 라벨 시퀀스 동일성
    r_sp, c_sp = SPEAKER_RE.findall(rt), SPEAKER_RE.findall(ct)
    if r_sp != c_sp:
        problems.append(f"화자 라벨 시퀀스 불일치 (원본 {len(r_sp)}개 vs 교정 {len(c_sp)}개).")

    # 3) 분량 비율 — 급격한 축소는 요약/누락, 급격한 증가는 환각 의심
    r_chars = len(re.sub(r"\s", "", rt))
    c_chars = len(re.sub(r"\s", "", ct))
    ratio = (c_chars / r_chars) if r_chars else 1.0
    if ratio < 0.7:
        problems.append(f"분량 급감 (원본 대비 {ratio:.0%}). 내용 누락/요약 의심.")
    elif ratio < 0.85:
        warnings.append(f"분량 다소 감소 ({ratio:.0%}). 적극적 교정이면 정상일 수 있음.")
    elif ratio > 1.3:
        warnings.append(f"분량 급증 ({ratio:.0%}). 환각/중복 확인 권장.")

    ok = not problems
    print(f"[verify] {'✅ 통과' if ok else '❌ 문제 발견'} — "
          f"타임스탬프 {len(c_ts)}개, 화자라벨 {len(c_sp)}개, 분량비 {ratio:.0%}")
    for p in problems:
        print(f"  ❌ {p}")
    for w in warnings:
        print(f"  ⚠️  {w}")
    print(json.dumps({"ok": ok, "problems": problems, "warnings": warnings,
                      "length_ratio": round(ratio, 3)}, ensure_ascii=False))
    sys.exit(0 if ok else 2)


# --------------------------------------------------------------------------- #
# glossary-add  (학습)
# --------------------------------------------------------------------------- #
def cmd_glossary_add(args):
    path = Path(args.glossary) if args.glossary else DEFAULT_GLOSSARY
    gloss = load_glossary(path)
    variants = [v.strip() for v in (args.variants or "").split(",") if v.strip()]

    entries = gloss.setdefault("entries", [])
    existing = next((e for e in entries if e["canonical"] == args.canonical), None)
    if existing:
        before = set(existing.get("variants", []))
        merged = list(before | set(variants))
        existing["variants"] = sorted(merged)
        if args.domain:
            existing["domain"] = args.domain
        if args.note:
            existing["note"] = args.note
        if args.safe:
            existing["safe_replace"] = True
        action = f"기존 항목 '{args.canonical}' 갱신 (variants {len(before)}→{len(merged)})"
    else:
        entries.append({
            "canonical": args.canonical,
            "variants": sorted(set(variants)),
            "domain": args.domain or "",
            "safe_replace": bool(args.safe),
            "note": args.note or "",
        })
        action = f"신규 항목 '{args.canonical}' 추가"

    from datetime import date  # noqa: 로컬 import (스크립트 실행시에만 필요)
    gloss["updated"] = date.today().isoformat()
    path.write_text(json.dumps(gloss, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[glossary-add] {action} → {path}")


def main():
    parser = argparse.ArgumentParser(description="ElevenLabs STT 후처리 유틸리티")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("glossary-apply", help="safe_replace 항목 결정적 치환")
    p.add_argument("file")
    p.add_argument("--glossary")
    p.add_argument("--out")
    p.set_defaults(func=cmd_glossary_apply)

    p = sub.add_parser("context-hints", help="전사본 스캔해 관련 도메인/용어 힌트 출력")
    p.add_argument("rawfile")
    p.add_argument("--glossary")
    p.set_defaults(func=cmd_context_hints)

    p = sub.add_parser("keyterms", help="용어집 canonical → keyterms 목록 (업스트림 바이어싱)")
    p.add_argument("--glossary")
    p.add_argument("--domains", help="쉼표구분 도메인 필터 (미지정 시 전체)")
    p.add_argument("--extra", help="쉼표구분 추가 keyterm")
    p.add_argument("--out", help="파일로 저장 (미지정 시 stdout, 줄단위)")
    p.set_defaults(func=cmd_keyterms)

    p = sub.add_parser("verify", help="교정본 구조 무결성 검증")
    p.add_argument("raw")
    p.add_argument("corrected")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("glossary-add", help="새 매핑 누적 (학습)")
    p.add_argument("--canonical", required=True)
    p.add_argument("--variants", help="쉼표구분")
    p.add_argument("--domain")
    p.add_argument("--note")
    p.add_argument("--safe", action="store_true", help="safe_replace=true 로 등록")
    p.add_argument("--glossary")
    p.set_defaults(func=cmd_glossary_add)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
