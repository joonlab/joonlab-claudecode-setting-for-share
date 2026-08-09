#!/usr/bin/env python3
"""claude-session-reaper — 방치된 claude CLI 세션을 찾아 리포트하고, 승인 시 종료한다.

배경
----
모든 세션이 ~/에서 실행되고 cmux 워크스페이스가 수십 개인 환경에서는 claude 프로세스가
"닫는 규칙이 없어서" 며칠씩 상주한다(2026-07-28 실측: 27개 / 17.3GB / 최고령 10.2일 무대화).
resumeCommands + autoResumeAgentSessions=false 로 복구 경로는 이미 있으므로, 방치분은
종료하고 필요할 때 --resume 으로 되살리는 편이 옳다.

유휴 판정
--------
1차 신호는 **제어 터미널(/dev/ttysNNN)의 mtime**이다. claude 는 렌더링할 때마다 tty 에 쓰므로
"이 터미널이 조용한 시간"을 직접 측정한다. 세션 인덱스보다 항상 작게 나오므로 보수적이고,
--session-id 인자가 없는 프로세스(cmux 복원분 등)까지 빠짐없이 커버한다.
sessions-index.json 의 lastTimestamp 는 참고 지표로만 함께 보여준다.

안전 규칙
--------
- 자기 자신(이 스크립트를 띄운 claude)과 그 조상은 절대 대상에서 제외한다.
- 기본 동작은 리포트. --reap 은 목록만 출력하고, 실제 종료는 --yes 를 더해야 실행된다.
- SIGTERM 만 보낸다(SIGKILL 없음). 대화는 매 메시지 jsonl 에 append 되므로 유실되지 않는다.
- 종료 대상은 프로세스뿐이다. cmux 워크스페이스/레이아웃/색은 건드리지 않는다.
- 종료분은 ~/.claude/logs/session-reaper.log 에 전량 기록한다(복구 근거).

사용
----
  claude-session-reaper.py                    # 리포트
  claude-session-reaper.py --hours 24         # 임계 바꿔 리포트
  claude-session-reaper.py --reap             # 종료 대상 목록만(드라이런)
  claude-session-reaper.py --reap --yes       # 실제 종료
  claude-session-reaper.py --json             # 기계 판독
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import signal
import subprocess
import sys

HOME = os.path.expanduser("~")
INDEX = os.path.join(HOME, ".claude/sessions-index.json")
CMUX_JSON = os.path.join(HOME, ".config/cmux/cmux.json")
LOG = os.path.join(HOME, ".claude/logs/session-reaper.log")

DEFAULT_HOURS = 72.0          # 이 시간 넘게 조용하면 종료 대상
CANDIDATE_HOURS = 24.0        # 이 시간 넘으면 "후보"로 표시만
CLAUDE_BIN_MARK = ".local/bin/claude"

SID_RE = re.compile(r"--(?:session-id|resume)\s+([0-9a-f-]{36})")


def ps_rows():
    """실행 중인 claude CLI 프로세스 목록. uv 등 자식 래퍼는 제외."""
    out = subprocess.run(
        ["ps", "-eo", "pid,ppid,tty,etime,rss,lstart,args"],
        capture_output=True,
    ).stdout.decode("utf-8", "replace")
    rows = []
    for line in out.split("\n"):
        if CLAUDE_BIN_MARK not in line or " uv " in line:
            continue
        f = line.split()
        if len(f) < 11:
            continue
        pid, ppid, tty, etime, rss = f[0], f[1], f[2], f[3], f[4]
        lstart = " ".join(f[5:10])
        m = SID_RE.search(line)
        rows.append(
            {
                "pid": int(pid),
                "ppid": int(ppid),
                "tty": tty,
                "etime": etime,
                "rss_mb": int(rss) / 1024,
                "started": lstart,
                "session_id": m.group(1) if m else None,
            }
        )
    return rows


def self_ancestry() -> set[int]:
    """이 스크립트의 조상 PID 전부. 자기 세션을 죽이지 않기 위한 방어."""
    seen, pid = set(), os.getpid()
    while pid and pid > 1 and pid not in seen:
        seen.add(pid)
        try:
            out = subprocess.run(
                ["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True
            ).stdout.decode().strip()
            pid = int(out) if out else 0
        except Exception:
            break
    return seen


def tty_idle_hours(tty: str) -> float | None:
    """제어 터미널이 마지막으로 쓰인 뒤 흐른 시간."""
    if not tty or tty in ("??", "?"):
        return None
    try:
        return (dt.datetime.now().timestamp() - os.stat(f"/dev/{tty}").st_mtime) / 3600
    except OSError:
        return None


def load_index() -> dict:
    try:
        with open(INDEX) as fh:
            return {i["sessionId"]: i for i in json.load(fh)["items"]}
    except Exception:
        return {}


def registered_resume_ids() -> set[str]:
    """cmux.json 에 resume 커맨드가 등록된 세션 ID (종료해도 되살리기 쉬운 것)."""
    try:
        with open(CMUX_JSON) as fh:
            body = "\n".join(
                l for l in fh.read().split("\n") if not l.strip().startswith("//")
            )
        ids = set()
        for rc in json.loads(body).get("terminal", {}).get("resumeCommands", []) or []:
            for tok in rc.get("commandPrefix", []):
                if re.fullmatch(r"[0-9a-f-]{36}", tok or ""):
                    ids.add(tok)
        return ids
    except Exception:
        return set()


def collect(hours: float):
    index = load_index()
    resumable = registered_resume_ids()
    mine = self_ancestry()
    now_utc = dt.datetime.now(dt.timezone.utc)

    out = []
    for r in ps_rows():
        r["is_self"] = r["pid"] in mine
        r["tty_idle"] = tty_idle_hours(r["tty"])
        info = index.get(r["session_id"] or "")
        if info:
            last = dt.datetime.fromisoformat(info["lastTimestamp"].replace("Z", "+00:00"))
            r["session_idle"] = (now_utc - last).total_seconds() / 3600
            r["preview"] = (info.get("preview") or "").replace("\n", " ")[:60]
        else:
            r["session_idle"] = None
            r["preview"] = ""
        r["resume_registered"] = bool(r["session_id"] and r["session_id"] in resumable)

        idle = r["tty_idle"]
        if r["is_self"] or idle is None:
            r["verdict"] = "keep"
        elif idle >= hours:
            r["verdict"] = "reap"
        elif idle >= CANDIDATE_HOURS:
            r["verdict"] = "candidate"
        else:
            r["verdict"] = "active"
        out.append(r)
    return sorted(out, key=lambda x: -(x["tty_idle"] or -1))


def fmt_table(rows, hours):
    VERDICT = {"reap": "종료대상", "candidate": "후보", "active": "활성", "keep": "보호"}
    lines = [
        f"{'PID':>6} {'TTY':>8} {'터미널조용':>10} {'마지막대화':>10} {'RSS':>7} {'판정':>8}  미리보기",
        "-" * 104,
    ]
    for r in rows:
        ti = f"{r['tty_idle']:8.1f}h" if r["tty_idle"] is not None else "      ??"
        si = f"{r['session_idle']:8.1f}h" if r["session_idle"] is not None else "      --"
        mark = "★" if r["is_self"] else " "
        lines.append(
            f"{r['pid']:>6} {r['tty']:>8} {ti:>10} {si:>10} {r['rss_mb']:6.0f}M "
            f"{VERDICT[r['verdict']]:>8}{mark} {r['preview'][:44]}"
        )
    reap = [r for r in rows if r["verdict"] == "reap"]
    cand = [r for r in rows if r["verdict"] == "candidate"]
    lines += [
        "",
        f"총 {len(rows)}개 · 합계 {sum(r['rss_mb'] for r in rows)/1024:.1f} GB",
        f"종료대상(터미널 {hours:.0f}h 이상 조용): {len(reap)}개 · "
        f"회수 {sum(r['rss_mb'] for r in reap)/1024:.1f} GB",
        f"후보({CANDIDATE_HOURS:.0f}h~{hours:.0f}h): {len(cand)}개 · "
        f"{sum(r['rss_mb'] for r in cand)/1024:.1f} GB",
        "★ = 이 스크립트를 실행한 세션(항상 보호)",
    ]
    return "\n".join(lines)


def reap(rows, yes: bool, hours: float):
    targets = [r for r in rows if r["verdict"] == "reap"]
    if not targets:
        print(f"터미널이 {hours:.0f}시간 이상 조용한 세션이 없습니다. 종료할 것 없음.")
        return 0

    print(f"■ 종료 대상 {len(targets)}개 "
          f"(회수 예상 {sum(r['rss_mb'] for r in targets)/1024:.1f} GB)\n")
    for r in targets:
        rs = "resume 등록됨" if r["resume_registered"] else (
            "resume 미등록" if r["session_id"] else "세션ID 미상 → --resume 목록에서 선택 필요")
        print(f"  pid {r['pid']:>6} {r['tty']:>8}  조용 {r['tty_idle']:5.1f}h  "
              f"{r['rss_mb']:5.0f}M  [{rs}]")
        print(f"          {r['preview'] or '(미리보기 없음)'}")
    print("\n· 프로세스만 종료합니다. cmux 워크스페이스·레이아웃·색은 그대로 남습니다.")
    print("· 대화는 jsonl 에 이미 저장돼 있어 유실되지 않습니다.")

    if not yes:
        print("\n드라이런입니다. 실제 종료하려면 --yes 를 붙여 다시 실행하세요.")
        return 0

    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    killed = 0
    with open(LOG, "a") as fh:
        for r in targets:
            try:
                os.kill(r["pid"], signal.SIGTERM)
                killed += 1
                status = "TERM"
            except ProcessLookupError:
                status = "already-gone"
            except Exception as exc:
                status = f"fail:{exc}"
            fh.write(json.dumps({
                "at": stamp, "status": status, "pid": r["pid"], "tty": r["tty"],
                "tty_idle_h": round(r["tty_idle"], 1), "rss_mb": round(r["rss_mb"]),
                "session_id": r["session_id"], "started": r["started"],
                "preview": r["preview"],
            }, ensure_ascii=False) + "\n")
            print(f"  {status:>12}  pid {r['pid']}")
    print(f"\n종료 {killed}개. 기록: {LOG}")
    return killed


def main():
    ap = argparse.ArgumentParser(description="방치된 claude 세션 리포트/종료")
    ap.add_argument("--hours", type=float, default=DEFAULT_HOURS,
                    help=f"종료 임계(터미널 무활동 시간, 기본 {DEFAULT_HOURS:.0f})")
    ap.add_argument("--reap", action="store_true", help="종료 모드(기본은 드라이런)")
    ap.add_argument("--yes", action="store_true", help="--reap 과 함께 쓸 때만 실제 종료")
    ap.add_argument("--json", action="store_true", help="JSON 출력")
    a = ap.parse_args()

    rows = collect(a.hours)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1, default=str))
        return
    if a.reap:
        reap(rows, a.yes, a.hours)
        return
    print(fmt_table(rows, a.hours))


if __name__ == "__main__":
    sys.exit(main())
