#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cmux-browser-gc.py — cmux 브라우저 탭(surface) 자동 정리 훅 (LRU eviction)

배경 (2026-07-24 실측):
  cmux browser 조사 세션이 브라우저 탭 319개를 남긴 상태에서 cmux 메인스레드가
  매 디스플레이 사이클마다 44단계 AutoLayout 재귀(NSView _layoutSubtreeWithOldSize)를
  돌면서 CPU 100~105%, WindowServer 48% 상시 점유. 탭 정리 직후 cmux 1.6~5%,
  load average 5.72 → 1.89 로 복귀. 즉 렉의 원인은 "탭 수 × 탭 제목 갱신" 곱.

동작 (PostToolUse / Bash):
  · 워크스페이스별 브라우저 탭 > PER_WS   → 오래된 것부터 PER_WS 까지 정리
  · 전역 브라우저 탭          > GLOBAL   → 오래된 것부터 GLOBAL 까지 추가 정리
  · '오래된' 기준 = surface ref 할당번호 오름차순 (= 생성 순서. cmux tree에 타임스탬프 없음)

보호 (절대 닫지 않음):
  · 터미널 / 에이전트 서피스 (브라우저 타입만 대상)
  · focused / selected / active / selected_in_pane 인 브라우저 탭 (= 지금 보고 있는 탭)

복구:
  닫은 탭의 제목·URL을 전량 로그에 남긴다 → ~/.claude/logs/cmux-browser-gc.log

환경변수:
  CMUX_BROWSER_GC_DISABLE=1    비활성화
  CMUX_BROWSER_GC_PER_WS=50    워크스페이스별 상한 (기본 50)
  CMUX_BROWSER_GC_GLOBAL=150   전역 상한 (기본 150)
  CMUX_BROWSER_GC_DRYRUN=1     실제로 닫지 않고 대상만 로그·보고
"""

import fcntl
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime

HOME = os.path.expanduser("~")
CFG = os.path.join(HOME, ".config/cmux/cmux.json")
LOG = os.path.join(HOME, ".claude", "logs", "cmux-browser-gc.log")
LOCK = "/tmp/cmux-browser-gc.lock"
STATE = "/tmp/cmux-browser-gc.state"

PER_WS = int(os.environ.get("CMUX_BROWSER_GC_PER_WS", "50"))
GLOBAL_CAP = int(os.environ.get("CMUX_BROWSER_GC_GLOBAL", "150"))
DRYRUN = os.environ.get("CMUX_BROWSER_GC_DRYRUN") == "1"
THROTTLE_SEC = 2.0  # 탭을 만들지 않는 명령(click/snapshot 등)에 대한 최소 재검사 간격

CLI_CANDIDATES = [
    "/Applications/cmux.app/Contents/Resources/bin/cmux",
    "/opt/homebrew/bin/cmux",
    "/usr/local/bin/cmux",
]

# 탭을 새로 만드는 명령 — 이 경우 스로틀을 무시하고 항상 검사
CREATING_RE = re.compile(r"browser\s+(?:--\S+\s+\S+\s+)*(?:open|open-split|new)\b")
# 훅 발동 대상 — cmux 브라우저를 건드리는 모든 명령
TRIGGER_RE = re.compile(r"\bcmux\b[^\n]*\bbrowser\b")


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}\n")
    except Exception:
        pass


def find_cli():
    for c in CLI_CANDIDATES:
        if os.access(c, os.X_OK):
            return c
    from shutil import which
    return which("cmux")


def socket_password():
    try:
        with open(CFG, encoding="utf-8") as f:
            return json.load(f).get("automation", {}).get("socketPassword")
    except Exception:
        return None


def cmux(cli, pw, *args, timeout=15):
    cmd = [cli]
    if pw:
        cmd += ["--password", pw]
    cmd += list(args)
    env = dict(os.environ, CMUX_QUIET="1")
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)


def surf_num(ref):
    """surface:428 → 428 (할당 순번 = 생성 순서)"""
    m = re.search(r"(\d+)$", ref or "")
    return int(m.group(1)) if m else 0


def collect(tree):
    """트리에서 브라우저 서피스만 평탄화."""
    items = []
    for w in tree.get("windows", []) or []:
        wref = w.get("ref")
        for ws in w.get("workspaces", []) or []:
            wsref = ws.get("ref")
            wstitle = ws.get("title") or "(무제)"
            for p in ws.get("panes", []) or []:
                for s in p.get("surfaces", []) or []:
                    if s.get("type") != "browser":
                        continue
                    protected = bool(
                        s.get("focused")
                        or s.get("selected")
                        or s.get("active")
                        or s.get("selected_in_pane")
                    )
                    items.append(
                        {
                            "window": wref,
                            "ws": wsref,
                            "ws_title": wstitle,
                            "ref": s.get("ref"),
                            "id": surf_num(s.get("ref")),
                            "title": (s.get("title") or "")[:80],
                            "url": s.get("url") or "",
                            "protected": protected,
                        }
                    )
    return items


def pick_victims(items):
    """워크스페이스별 상한 → 전역 상한 순으로 오래된 것부터 선정."""
    victims = []

    by_ws = defaultdict(list)
    for it in items:
        by_ws[it["ws"]].append(it)

    for lst in by_ws.values():
        if len(lst) <= PER_WS:
            continue
        over = len(lst) - PER_WS
        cands = sorted((x for x in lst if not x["protected"]), key=lambda x: x["id"])
        victims.extend(cands[:over])

    vrefs = {v["ref"] for v in victims}
    remaining = [it for it in items if it["ref"] not in vrefs]
    if len(remaining) > GLOBAL_CAP:
        over = len(remaining) - GLOBAL_CAP
        cands = sorted((x for x in remaining if not x["protected"]), key=lambda x: x["id"])
        victims.extend(cands[:over])

    return victims


def should_run(cmd):
    """이 Bash 명령 뒤에 GC를 돌릴지 판단 + 스로틀."""
    if not TRIGGER_RE.search(cmd):
        return False
    if CREATING_RE.search(cmd):
        return True  # 탭 생성 명령은 항상 검사
    try:
        last = os.path.getmtime(STATE)
        if time.time() - last < THROTTLE_SEC:
            return False
    except OSError:
        pass
    return True


def main():
    if os.environ.get("CMUX_BROWSER_GC_DISABLE") == "1":
        return

    try:
        payload = json.load(sys.stdin)
    except Exception:
        return

    if payload.get("tool_name") != "Bash":
        return
    cmd = (payload.get("tool_input") or {}).get("command") or ""
    if not should_run(cmd):
        return

    cli = find_cli()
    if not cli:
        return

    # 동시 실행 방지 (병렬 에이전트가 같이 GC 돌면 이중 종료 위험)
    try:
        lockf = open(LOCK, "w")
        fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception:
        return

    try:
        try:
            open(STATE, "w").close()
        except Exception:
            pass

        pw = socket_password()
        r = cmux(cli, pw, "tree", "--all", "--json")
        if r.returncode != 0 or not r.stdout.strip():
            return  # cmux 미실행 등 — 조용히 통과
        try:
            tree = json.loads(r.stdout)
        except Exception:
            return

        items = collect(tree)
        if not items:
            return

        victims = pick_victims(items)
        if not victims:
            return

        total_before = len(items)
        closed, failed = [], []
        for v in sorted(victims, key=lambda x: x["id"]):
            if DRYRUN:
                closed.append(v)
                continue
            try:
                rr = cmux(cli, pw, "close-surface", "--surface", v["ref"], "--window", v["window"])
                (closed if rr.returncode == 0 else failed).append(v)
            except Exception:
                failed.append(v)

        tag = "[DRYRUN] " if DRYRUN else ""
        by_ws_closed = defaultdict(int)
        for c in closed:
            by_ws_closed[c["ws_title"]] += 1

        log(
            f"{tag}정리 {len(closed)}개 (실패 {len(failed)}) | "
            f"전 {total_before} → 후 {total_before - len(closed)} | "
            f"cap ws={PER_WS} global={GLOBAL_CAP}"
        )
        for c in closed:
            log(f"{tag}  CLOSED [{c['ws_title']}] {c['ref']} | {c['title']} | {c['url']}")
        for fl in failed:
            log(f"{tag}  FAILED [{fl['ws_title']}] {fl['ref']} | {fl['url']}")

        if closed:
            detail = ", ".join(f"{k} {v}개" for k, v in by_ws_closed.items())
            print(
                f"🧹 cmux 브라우저 탭 자동정리: {tag}오래된 {len(closed)}개 닫음 "
                f"({detail}) — 전체 {total_before} → {total_before - len(closed)}개. "
                f"닫힌 탭 URL은 ~/.claude/logs/cmux-browser-gc.log 에 기록됨 "
                f"(상한: 워크스페이스별 {PER_WS} / 전역 {GLOBAL_CAP})."
            )
    finally:
        try:
            fcntl.flock(lockf, fcntl.LOCK_UN)
            lockf.close()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # 훅은 어떤 경우에도 도구 실행을 방해하면 안 됨
        log(f"ERROR {e!r}")
    sys.exit(0)
