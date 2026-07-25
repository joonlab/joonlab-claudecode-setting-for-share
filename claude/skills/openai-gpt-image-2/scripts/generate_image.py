# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""
OpenAI gpt-image-2 generator/editor.

Modes
-----
- Generation (default): text prompt -> image. Uses POST /v1/images/generations.
- Edit (when -i / --input is given): reference image(s) + prompt -> image.
  Uses POST /v1/images/edits with multipart/form-data.

Auth
----
Reads OPENAI_API_KEY from environment at every invocation (no caching).
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

BASE_URL = "https://api.openai.com/v1"
MODEL_ID = "gpt-image-2"

QUALITIES = ("low", "medium", "high", "auto")
FORMATS = ("png", "jpeg", "webp")
BACKGROUNDS = ("opaque", "auto")  # gpt-image-2 does NOT support "transparent"
MODERATIONS = ("low", "auto")

DEFAULT_OUT_DIR = Path.home() / "Downloads"

# Exponential backoff for 429 / 5xx
RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_RETRIES = 5
BACKOFF_BASE = 2  # 2, 4, 8, 16, 32 seconds


def _api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("[ERROR] OPENAI_API_KEY env var is not set.")
    return key


def _validate_size(size: str) -> None:
    """gpt-image-2 size constraints (skip if 'auto')."""
    if size == "auto":
        return
    try:
        w, h = (int(x) for x in size.lower().split("x"))
    except ValueError:
        sys.exit(f"[ERROR] --size must be 'auto' or WxH (got {size!r})")
    if max(w, h) > 3840:
        sys.exit(f"[ERROR] max edge must be <= 3840 (got {max(w, h)})")
    if w % 16 or h % 16:
        sys.exit(f"[ERROR] both edges must be multiples of 16 (got {w}x{h})")
    ratio = max(w, h) / min(w, h)
    if ratio > 3:
        sys.exit(f"[ERROR] long:short ratio must be <= 3:1 (got {ratio:.2f})")
    total = w * h
    if not (655_360 <= total <= 8_294_400):
        sys.exit(f"[ERROR] total pixels must be in [655,360, 8,294,400] (got {total:,})")


def _post_with_retry(url: str, *, headers: dict, **kwargs) -> requests.Response:
    last_err: str = ""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.post(url, headers=headers, timeout=300, **kwargs)
        except requests.RequestException as e:
            last_err = f"network error: {e}"
            if attempt == MAX_RETRIES:
                sys.exit(f"[ERROR] {last_err}")
            wait = BACKOFF_BASE ** attempt
            print(f"[retry {attempt}/{MAX_RETRIES}] {last_err} — sleeping {wait}s",
                  file=sys.stderr)
            time.sleep(wait)
            continue

        if resp.status_code == 200:
            return resp
        if resp.status_code in RETRY_STATUSES and attempt < MAX_RETRIES:
            wait = BACKOFF_BASE ** attempt
            ra = resp.headers.get("Retry-After")
            if ra and ra.isdigit():
                wait = max(wait, int(ra))
            print(f"[retry {attempt}/{MAX_RETRIES}] HTTP {resp.status_code} "
                  f"— sleeping {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        # Non-retryable, surface the body.
        sys.exit(f"[ERROR] HTTP {resp.status_code}: {resp.text[:1500]}")
    sys.exit(f"[ERROR] exhausted retries: {last_err}")


def _save_b64(b64: str, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(b64))
    return out


def _default_filename(prefix: str, fmt: str) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return DEFAULT_OUT_DIR / f"{prefix}_{ts}.{fmt}"


def _print_usage_summary(usage: dict) -> None:
    if not usage:
        return
    itd = usage.get("input_tokens_details", {}) or {}
    otd = usage.get("output_tokens_details", {}) or {}
    text_in = itd.get("text_tokens", 0) or 0
    image_in = itd.get("image_tokens", 0) or 0
    image_out = otd.get("image_tokens", 0) or usage.get("output_tokens", 0) or 0
    cost = (
        text_in / 1_000_000 * 5.0
        + image_in / 1_000_000 * 8.0
        + image_out / 1_000_000 * 30.0
    )
    print(f"  usage: in={usage.get('input_tokens', 0)} "
          f"out={usage.get('output_tokens', 0)} "
          f"(text_in={text_in}, image_in={image_in}, image_out={image_out}) "
          f"cost≈${cost:.4f}")


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def generate(args: argparse.Namespace) -> None:
    _validate_size(args.size)
    payload: dict = {
        "model": MODEL_ID,
        "prompt": args.prompt,
        "size": args.size,
        "quality": args.quality,
        "n": args.n,
        "output_format": args.format,
        "background": args.background,
        "moderation": args.moderation,
    }
    if args.compression is not None and args.format in ("jpeg", "webp"):
        payload["output_compression"] = args.compression
    if args.user:
        payload["user"] = args.user

    headers = {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
    }
    print(f"[gpt-image-2] generating n={args.n} size={args.size} "
          f"quality={args.quality} format={args.format}")
    resp = _post_with_retry(
        f"{BASE_URL}/images/generations",
        headers=headers,
        data=json.dumps(payload),
    )
    body = resp.json()
    _emit(body, args, prefix="gpt-image-2")


# ---------------------------------------------------------------------------
# Edit
# ---------------------------------------------------------------------------

def edit(args: argparse.Namespace) -> None:
    _validate_size(args.size)
    inputs = [Path(p).expanduser() for p in args.input]
    if len(inputs) > 16:
        sys.exit(f"[ERROR] gpt-image-2 accepts at most 16 input images (got {len(inputs)})")
    for p in inputs:
        if not p.exists():
            sys.exit(f"[ERROR] input image not found: {p}")

    fields: list[tuple[str, tuple]] = [
        ("model", (None, MODEL_ID)),
        ("prompt", (None, args.prompt)),
        ("size", (None, args.size)),
        ("quality", (None, args.quality)),
        ("n", (None, str(args.n))),
        ("output_format", (None, args.format)),
    ]
    for p in inputs:
        mime = mimetypes.guess_type(p.name)[0] or "image/png"
        fields.append(("image[]", (p.name, p.read_bytes(), mime)))
    if args.mask:
        m = Path(args.mask).expanduser()
        if not m.exists():
            sys.exit(f"[ERROR] mask not found: {m}")
        fields.append(("mask", (m.name, m.read_bytes(), "image/png")))

    headers = {"Authorization": f"Bearer {_api_key()}"}
    print(f"[gpt-image-2] editing inputs={len(inputs)} "
          f"size={args.size} quality={args.quality}")
    resp = _post_with_retry(
        f"{BASE_URL}/images/edits",
        headers=headers,
        files=fields,
    )
    body = resp.json()
    _emit(body, args, prefix="gpt-image-2_edit")


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def _emit(body: dict, args: argparse.Namespace, *, prefix: str) -> None:
    data = body.get("data") or []
    if not data:
        sys.exit(f"[ERROR] no data in response: {body}")

    saved: list[Path] = []
    for i, item in enumerate(data):
        if args.output:
            out = Path(args.output).expanduser()
            if len(data) > 1:
                out = out.with_stem(f"{out.stem}_{i:02d}")
        else:
            base = _default_filename(prefix, args.format)
            out = base if len(data) == 1 else base.with_stem(f"{base.stem}_{i:02d}")
        saved.append(_save_b64(item["b64_json"], out))
        revised = item.get("revised_prompt")
        print(f"  ✓ saved: {saved[-1]}")
        if revised:
            print(f"    revised_prompt: {revised[:200]}")

    _print_usage_summary(body.get("usage", {}))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="OpenAI gpt-image-2 generator/editor",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("prompt", help="Text prompt (max 32,000 chars)")
    p.add_argument("-o", "--output",
                   help="Output file path. Default: ~/Downloads/<prefix>_<timestamp>.<fmt>")
    p.add_argument("-i", "--input", action="append", default=[],
                   help="Reference image (repeatable; max 16). Triggers edit mode.")
    p.add_argument("--mask",
                   help="Edit-mode mask image (PNG with alpha). Optional.")
    p.add_argument("--size", default="auto",
                   help="'auto' or WxH (max edge 3840, both 16-mult, ratio<=3:1, "
                        "total px 655,360-8,294,400)")
    p.add_argument("--quality", default="high", choices=QUALITIES)
    p.add_argument("--format", default="png", choices=FORMATS,
                   help="output_format")
    p.add_argument("--compression", type=int, default=None,
                   help="output_compression 0-100 (jpeg/webp only)")
    p.add_argument("--background", default="auto", choices=BACKGROUNDS,
                   help="gpt-image-2 does NOT support 'transparent'")
    p.add_argument("--moderation", default="auto", choices=MODERATIONS)
    p.add_argument("-n", type=int, default=1, help="number of images (1-10)")
    p.add_argument("--user", default=None, help="end-user identifier")
    return p


def main() -> None:
    args = build_parser().parse_args()
    if args.input:
        edit(args)
    else:
        generate(args)


if __name__ == "__main__":
    main()
