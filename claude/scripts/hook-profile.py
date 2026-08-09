#!/usr/bin/env python3
"""settings.json 에 배선된 훅들의 실행시간·출력량을 실측한다.

왜 필요한가
----------
"요즘 좀 느린 것 같다"는 추측으로는 원인을 절대 못 찾는다. 2026-07-29 에 실제로 드러난 게
그랬다 — 체감 지연의 정체는 새로 붙인 게이트가 아니라 **pyenv shim 이었다**(python3 호출 하나에
80ms, 실 인터프리터는 10ms). PreToolUse matcher `*` 에 걸린 훅이면 그게 모든 툴콜에 붙는다.

이 스크립트는 각 훅에 대표 stdin 페이로드를 물려 median 실행시간과 출력 문자수를 잰다.
memory-guard·cmux-spin-guard 가 메모리와 CPU 를 수치로 바꾼 것처럼, 훅 지연을 수치로 바꾼다.

출력량도 같이 재는 이유: 느린 훅보다 **수다스러운 훅이 더 해롭다.** 훅 출력은 모델 컨텍스트로
들어가는데, 길면 잘리고 모델은 잘린 사실을 모른다. 성공했을 때 아무 말도 하지 않는 게 정답이다.

사용
----
    python3 ~/.claude/scripts/hook-profile.py              # 전체
    python3 ~/.claude/scripts/hook-profile.py --event PreToolUse
    python3 ~/.claude/scripts/hook-profile.py --runs 15
"""

import argparse
import json
import os
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
SETTINGS = os.path.join(HOME, ".claude", "settings.json")

# 이벤트별 대표 페이로드 — 실제 훅이 받는 모양과 같게 유지할 것
PAYLOAD = {
    "PreToolUse": {"tool_name": "Read", "tool_input": {"file_path": "/tmp/x.txt"}},
    "PostToolUse": {"tool_name": "Edit", "tool_input": {"file_path": "/tmp/x.txt"},
                    "tool_response": {"filePath": "/tmp/x.txt"}},
    "PostToolUseFailure": {"tool_name": "Bash", "tool_input": {"command": "false"}},
    "UserPromptSubmit": {"prompt": "테스트 프롬프트"},
    "Stop": {"stop_hook_active": False, "background_tasks": [], "last_assistant_message": "ok"},
    "StopFailure": {"stop_hook_active": False},
    "SessionStart": {"source": "startup"},
    "PreCompact": {"trigger": "manual"},
    "PermissionRequest": {"tool_name": "Bash", "tool_input": {"command": "ls"}},
}
BASE = {"session_id": "hook-profile-probe", "cwd": HOME,
        "transcript_path": "/tmp/nonexistent.jsonl", "permission_mode": "default"}


def describe(h):
    if h.get("type") == "command":
        cmd = h.get("command", "")
        if h.get("args"):
            cmd = f"{cmd} {' '.join(h['args'])}"
        return cmd
    return f"<{h.get('type')} hook>"


def measure(hook, event, runs):
    cmd, args = hook.get("command", ""), hook.get("args")
    payload = json.dumps({**BASE, "hook_event_name": event, **PAYLOAD.get(event, {})})
    if args is not None:
        argv, shell = [os.path.expanduser(cmd), *[os.path.expanduser(a) for a in args]], False
    else:
        argv, shell = cmd, True

    times, out_len, codes = [], 0, set()
    for _ in range(runs):
        t0 = time.perf_counter()
        try:
            r = subprocess.run(argv, shell=shell, input=payload, capture_output=True,
                               text=True, timeout=30)
            codes.add(r.returncode)
            out_len = max(out_len, len(r.stdout or "") + len(r.stderr or ""))
        except subprocess.TimeoutExpired:
            codes.add("TIMEOUT")
        except Exception as exc:
            codes.add(f"ERR:{type(exc).__name__}")
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    return times[len(times) // 2], max(times), out_len, codes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", help="이 이벤트만 측정")
    ap.add_argument("--runs", type=int, default=7)
    a = ap.parse_args()

    with open(SETTINGS, encoding="utf-8") as fh:
        hooks = (json.load(fh)).get("hooks", {})

    print(f"{'이벤트':<20} {'matcher':<24} {'median':>9} {'max':>9} {'출력':>7}  훅")
    print("─" * 118)
    totals = {}
    for event, groups in sorted(hooks.items()):
        if a.event and event != a.event:
            continue
        for g in groups:
            for h in g.get("hooks", []):
                if h.get("type") != "command":
                    print(f"{event:<20} {g.get('matcher', '(없음)'):<24} {'—':>9} {'—':>9} "
                          f"{'—':>7}  {describe(h)}")
                    continue
                med, mx, olen, codes = measure(h, event, a.runs)
                totals[event] = totals.get(event, 0) + med
                flag = ""
                if med > 100:
                    flag = "  ⚠ 느림"
                if olen > 2000:
                    flag += "  ⚠ 출력 많음"
                if any(isinstance(c, str) for c in codes):
                    flag += f"  ⚠ {codes}"
                label = describe(h)
                label = label if len(label) <= 52 else "…" + label[-51:]
                print(f"{event:<20} {g.get('matcher', '(없음)'):<24} {med:>7.1f}ms "
                      f"{mx:>7.1f}ms {olen:>6}자  {label}{flag}")
    print("─" * 118)
    print("이벤트별 합계(같은 이벤트의 훅은 병렬 실행되므로 실제 벽시계는 max 에 가깝다):")
    for e, t in sorted(totals.items(), key=lambda x: -x[1]):
        print(f"  {e:<22} {t:>7.1f}ms")
    print("\n주의: PreToolUse matcher '*' 의 비용은 **모든 툴콜**에 곱해진다.")


if __name__ == "__main__":
    sys.exit(main())
