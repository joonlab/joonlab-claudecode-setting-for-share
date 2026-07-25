# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Compose a structured 11-slot prompt for gpt-image-2.

Inspired by the prompt-subtraction methodology — each slot represents a
controllable visual lever; missing slots produce uncontrollable output.
See ../references/prompt-contract.md for full guidance.

Usage
-----
    # Quick: brief only (other slots stay empty unless defaults kick in)
    python compose_prompt.py --brief "rainy Seoul cinematic poster, red umbrella"

    # JSON file with any subset of slot keys
    python compose_prompt.py --json brief.json

    # Pipe straight into generate_image.py
    python compose_prompt.py --brief "..." --output-spec "1536x1024, high, png" \
        | xargs -I{} uv run generate_image.py "{}"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SLOTS: list[tuple[str, str]] = [
    ("purpose", "Purpose"),
    ("brief", "Core brief"),
    ("required", "Required elements"),
    ("context", "Context / environment"),
    ("style", "Style / rendering"),
    ("composition", "Composition / framing"),
    ("lighting", "Light / material / color"),
    ("layout", "Layout / spatial relationships"),
    ("text", "Text rules"),
    ("constraints", "Constraints / bans / fixed details"),
    ("output", "Output"),
]
VALID_KEYS = {k for k, _ in SLOTS}

DEFAULT_CONSTRAINTS = "no watermark, no unwanted logo, no extra text unless requested"
DEFAULT_OUTPUT = "high-resolution PNG, quality high"


def load_data(args: argparse.Namespace) -> dict[str, str]:
    data: dict[str, str] = {}

    if args.json:
        path = Path(args.json).expanduser()
        if not path.exists():
            sys.exit(f"[ERROR] --json file not found: {path}")
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            sys.exit(f"[ERROR] invalid JSON: {e}")
        if not isinstance(obj, dict):
            sys.exit("[ERROR] --json must contain a JSON object")
        unknown = set(obj.keys()) - VALID_KEYS
        if unknown:
            sys.exit(f"[ERROR] unknown slot keys: {sorted(unknown)}. "
                     f"Valid keys: {sorted(VALID_KEYS)}")
        data.update({k: "" if v is None else str(v) for k, v in obj.items()})

    if args.brief:
        data.setdefault("brief", args.brief)
    if args.purpose:
        data.setdefault("purpose", args.purpose)
    if args.output_spec:
        data["output"] = args.output_spec

    return data


def compose(args: argparse.Namespace) -> str:
    data = load_data(args)

    constraints_default = "" if args.no_default_constraints else DEFAULT_CONSTRAINTS
    output_default = "" if args.no_default_output else DEFAULT_OUTPUT

    lines: list[str] = []
    for key, label in SLOTS:
        value = data.get(key, "").strip()
        if not value:
            if key == "constraints":
                value = constraints_default
            elif key == "output":
                value = output_default
        if value:
            lines.append(f"[{label}] {value}")

    if not lines:
        sys.exit("[ERROR] provide at least --brief or --json with one slot")

    if args.format == "single-line":
        return " ".join(lines)
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(
        description="Compose 11-slot prompt for gpt-image-2",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Slot keys (use in --json):\n  "
            + ", ".join(k for k, _ in SLOTS)
            + "\n\nSee references/prompt-contract.md for slot definitions and "
            "iteration-by-subtraction guidance."
        ),
    )
    p.add_argument("--brief", help="Core brief (one-sentence essence)")
    p.add_argument("--purpose", help="Purpose / deliverable type")
    p.add_argument("--json", help="JSON file with slot key→value object")
    p.add_argument("--output-spec",
                   help="Override [Output] slot (e.g. '1536x1024, high, png')")
    p.add_argument("--no-default-constraints", action="store_true",
                   help="Skip the default no-watermark/no-logo constraint line")
    p.add_argument("--no-default-output", action="store_true",
                   help="Skip the default output spec when none provided")
    p.add_argument("--format", choices=["multiline", "single-line"],
                   default="multiline",
                   help="multiline (default) or single-line for piping into generate_image.py")
    args = p.parse_args()

    print(compose(args))


if __name__ == "__main__":
    main()
