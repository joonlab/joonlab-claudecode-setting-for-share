# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Validate a gpt-image-2 image size BEFORE calling the API.

Constraints (from official Cookbook 2026-04-21 snapshot):
- both edges must be multiples of 16
- max edge < 3840px
- long:short ratio <= 3:1
- total pixels in [655,360, 8,294,400]

Reliability boundary:
- 2K (2,560×1,440 = 3,686,400 px) is the recommended upper bound
- above this is treated as "experimental" by the official guide

Usage
-----
    python check_size.py --size 1536x1024            # JSON output
    python check_size.py --size 4096x2160 --quiet    # exit 1 only on failure
    python check_size.py --suggest-presets           # list valid presets
"""

from __future__ import annotations

import argparse
import json
import re
import sys

VALID_PRESETS: list[tuple[str, str]] = [
    ("1024x1024", "Square (general default)"),
    ("1024x1536", "HD Portrait"),
    ("1536x1024", "HD Landscape"),
    ("2048x2048", "2K Square"),
    ("2048x1152", "2K Landscape"),
    ("2560x1440", "2K (QHD) — recommended upper reliability bound"),
    ("3824x2144", "≈4K Landscape (rounded down to satisfy max edge < 3840 + ÷16)"),
    ("2144x3824", "≈4K Portrait"),
]

PIXEL_MIN = 655_360
PIXEL_MAX = 8_294_400
MAX_EDGE = 3840
TWO_K_PIXELS = 2560 * 1440  # 3,686,400


def parse_size(s: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)x(\d+)", s.strip().lower())
    if not m:
        sys.exit(f"[ERROR] size must be WxH (e.g. 1536x1024), got {s!r}")
    return int(m.group(1)), int(m.group(2))


def check(size: str) -> dict:
    w, h = parse_size(size)
    long_edge = max(w, h)
    short_edge = min(w, h)
    pixels = w * h
    ratio = long_edge / short_edge

    checks = {
        "both_edges_multiple_of_16": (w % 16 == 0 and h % 16 == 0),
        "max_edge_under_3840": long_edge < MAX_EDGE,
        "ratio_within_3_to_1": ratio <= 3,
        "pixels_in_required_range": PIXEL_MIN <= pixels <= PIXEL_MAX,
    }
    ok = all(checks.values())

    warnings: list[str] = []
    suggestions: list[str] = []

    if long_edge >= MAX_EDGE:
        rounded = (MAX_EDGE - 16) // 16 * 16  # 3824
        new_short = rounded if h == long_edge else int(rounded / ratio) // 16 * 16
        warnings.append(
            f"max edge must be < 3840px (got {long_edge}). "
            f"Try {rounded}x{new_short if h != long_edge else int(rounded/ratio)//16*16} (rounded to ÷16)."
        )
    if w % 16 or h % 16:
        suggestions.append(
            f"round both edges to multiples of 16: "
            f"{w//16*16}x{h//16*16} or {(w//16+1)*16}x{(h//16+1)*16}"
        )
    if ratio > 3:
        warnings.append(
            f"aspect ratio {ratio:.2f}:1 exceeds 3:1 limit. "
            f"Try {long_edge}x{int(long_edge/3 / 16) * 16} (3:1) or shorten the long edge."
        )
    if pixels < PIXEL_MIN:
        warnings.append(
            f"total pixels {pixels:,} below minimum {PIXEL_MIN:,}. "
            f"Increase to at least 1024x640 or similar."
        )
    if pixels > PIXEL_MAX:
        warnings.append(
            f"total pixels {pixels:,} above maximum {PIXEL_MAX:,}. "
            f"Reduce dimensions."
        )
    if ok and pixels > TWO_K_PIXELS:
        warnings.append(
            f"size is valid but treated as EXPERIMENTAL "
            f"(pixels {pixels:,} > 2K threshold {TWO_K_PIXELS:,}). "
            f"Larger outputs are more variable; prefer ≤ 2560x1440 for reliability."
        )

    return {
        "ok": ok,
        "size": f"{w}x{h}",
        "width": w,
        "height": h,
        "pixels": pixels,
        "aspect_ratio": f"{ratio:.3f}:1",
        "long_edge": long_edge,
        "checks": checks,
        "within_2k_reliability_boundary": pixels <= TWO_K_PIXELS,
        "warnings": warnings,
        "suggestions": suggestions,
    }


def print_human(result: dict) -> None:
    sym = "✓" if result["ok"] else "✗"
    print(f"{sym} {result['size']}  ({result['pixels']:,} px, ratio {result['aspect_ratio']})")
    for k, v in result["checks"].items():
        mark = "✓" if v else "✗"
        print(f"   {mark} {k}")
    print(f"   {'✓' if result['within_2k_reliability_boundary'] else '⚠'} "
          f"within_2k_reliability_boundary")
    for w in result["warnings"]:
        print(f"   ⚠ {w}")
    for s in result["suggestions"]:
        print(f"   → {s}")


def list_presets() -> None:
    print("Valid gpt-image-2 size presets:\n")
    for size, label in VALID_PRESETS:
        r = check(size)
        sym = "✓" if r["ok"] else "✗"
        marker = "  " if r["within_2k_reliability_boundary"] else "★ "
        print(f"  {sym} {marker}{size:<12} {label}")
    print("\n★ = experimental (above 2K reliability boundary)")


def main() -> None:
    p = argparse.ArgumentParser(description="Validate a gpt-image-2 image size pre-flight.")
    p.add_argument("--size", help="WIDTHxHEIGHT to validate (e.g. 1536x1024)")
    p.add_argument("--json", action="store_true", help="output as JSON")
    p.add_argument("--quiet", action="store_true",
                   help="suppress output; exit code 0=valid, 1=invalid")
    p.add_argument("--suggest-presets", action="store_true",
                   help="list valid size presets and exit")
    args = p.parse_args()

    if args.suggest_presets:
        list_presets()
        return

    if not args.size:
        p.error("--size is required (or use --suggest-presets)")

    result = check(args.size)

    if args.quiet:
        sys.exit(0 if result["ok"] else 1)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_human(result)
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
