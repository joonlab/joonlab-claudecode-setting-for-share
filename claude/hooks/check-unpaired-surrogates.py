#!/usr/bin/env python3
"""
Detect unpaired UTF-16 surrogates that would break Claude API JSON serialization.

Modes:
  --pretooluse        : Read PreToolUse JSON from stdin, check tool_input.
                        Exit 2 with message → blocks tool call.
  --userpromptsubmit  : Read UserPromptSubmit JSON from stdin, check prompt.
                        Exit 0 with warning (non-blocking, just informs).

Why: Claude API rejects any request body containing unpaired UTF-16 surrogates
(U+D800-U+DBFF without following U+DC00-U+DFFF, or lone low surrogates) with
"400 The request body is not valid JSON: no low surrogate in string".
Once such a char enters the conversation context, every subsequent request fails.
"""
import json
import re
import sys

UNPAIRED_HIGH = re.compile(r'[\ud800-\udbff](?![\udc00-\udfff])')
UNPAIRED_LOW = re.compile(r'(?<![\ud800-\udbff])[\udc00-\udfff]')


def find_bad(obj, path=''):
    """Recursively scan dict/list/str for unpaired surrogates.
    Returns list of (path, char_repr, codepoint_hex)."""
    bad = []
    if isinstance(obj, str):
        for m in UNPAIRED_HIGH.finditer(obj):
            ch = m.group()
            bad.append((path, repr(ch), f'U+{ord(ch):04X}'))
        for m in UNPAIRED_LOW.finditer(obj):
            ch = m.group()
            bad.append((path, repr(ch), f'U+{ord(ch):04X}'))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            bad.extend(find_bad(v, f'{path}.{k}' if path else k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad.extend(find_bad(v, f'{path}[{i}]'))
    return bad


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else '--pretooluse'

    try:
        raw = sys.stdin.read()
        data = json.loads(raw)
    except Exception:
        sys.exit(0)

    if mode == '--pretooluse':
        target = data.get('tool_input', {})
        target_name = data.get('tool_name', 'unknown')
        bad = find_bad(target)
        if bad:
            print(
                f"BLOCKED: tool_input for '{target_name}' contains "
                f"{len(bad)} unpaired UTF-16 surrogate(s) — this WILL cause "
                f"'API Error: 400 no low surrogate' on all subsequent requests.",
                file=sys.stderr,
            )
            for path, ch, cp in bad[:10]:
                print(f"  - at '{path}': {ch} ({cp})", file=sys.stderr)
            print(
                "Fix: rewrite the tool input without the broken character "
                "(it usually came from corrupted external text — paste/OCR/scrape).",
                file=sys.stderr,
            )
            sys.exit(2)

    elif mode == '--userpromptsubmit':
        prompt = data.get('prompt', '')
        bad = find_bad(prompt)
        if bad:
            print(
                f"⚠️  Your prompt contains {len(bad)} unpaired UTF-16 surrogate(s) "
                f"(broken Unicode character). This will cause API 400 errors. "
                f"Codepoints found: " + ', '.join(cp for _, _, cp in bad[:5])
            )
            sys.exit(0)

    sys.exit(0)


if __name__ == '__main__':
    main()
