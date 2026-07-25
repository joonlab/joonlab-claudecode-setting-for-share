#!/bin/bash
# ============================================================
# Claude Code Status Line — 실시간 정보 fetcher
#   ① 환율 USD·JPY/KRW   (open.er-api.com, 키 불필요)
#   ② 다음 캘린더 일정    (TimeTree 준쓰비즈니스+준쓰다이어리)
#   ③ Claude Code 새 버전 (npm registry)
#
# 설계: stale-while-revalidate
#   - status line은 "캐시 파일만" 읽어 즉시 출력 → 절대 안 느려짐
#   - 캐시가 TTL을 넘기면 백그라운드(nohup)로만 갱신
#   - API 실패 시 직전 캐시를 그대로 유지(빈 값으로 덮어쓰지 않음)
# ============================================================

FX_CACHE="/tmp/claude-rt-fx.json"
CAL_CACHE="/tmp/claude-rt-cal.json"
VER_CACHE="/tmp/claude-rt-ver.txt"
TT="$HOME/.claude/skills/timetree/scripts/timetree_client.py"

# TimeTree 캘린더 ID (calendars 명령으로 확인)
CAL_BIZ="1066860138"     # 준쓰비즈니스 (업무)
CAL_DIARY="68870526"     # 준쓰다이어리 (개인)

FX_TTL=1800       # 환율: 30분
CAL_TTL=600       # 캘린더: 10분 (렌더 시점 재필터가 있어 끝난 일정은 TTL과 무관하게 바로 사라짐)
VER_TTL=21600     # CC 버전: 6시간

now_s=$(date +%s)

# ---------- 갱신 함수 ----------
update_fx() {
    curl -s --max-time 8 "https://open.er-api.com/v6/latest/USD" 2>/dev/null \
        | python3 -c "
import json, sys
try:
    d = json.load(sys.stdin); r = d['rates']; k = r['KRW']; j = r['JPY']
    print(json.dumps({'usd_krw': f'{round(k):,}', 'jpy100_krw': f'{round(k/j*100):,}'}))
except Exception:
    sys.exit(1)
" > "$FX_CACHE.tmp" 2>/dev/null
    if [ -s "$FX_CACHE.tmp" ]; then mv "$FX_CACHE.tmp" "$FX_CACHE"; else rm -f "$FX_CACHE.tmp"; fi
}

update_cal() {
    local today end biz diary
    today=$(date +%Y-%m-%d)
    end=$(date -v+45d +%Y-%m-%d 2>/dev/null || date -d "+45 days" +%Y-%m-%d)
    biz=$(python3 "$TT" events list --calendar "$CAL_BIZ" --from "$today" --to "$end" --json 2>/dev/null)
    diary=$(python3 "$TT" events list --calendar "$CAL_DIARY" --from "$today" --to "$end" --json 2>/dev/null)
    # 둘 다 배열이 아니면(인증 만료 등) 기존 캐시 유지
    case "$biz$diary" in *'['*) : ;; *) return 1 ;; esac
    printf '%s' "$biz"   > /tmp/claude-rt-cal-biz.json
    printf '%s' "$diary" > /tmp/claude-rt-cal-diary.json
    # 캐시에는 '아직 안 끝난' 향후 일정 리스트를 저장한다.
    # 실제 '다음 일정' 선택은 렌더 시점(아래 출력부)에서 다시 하므로
    # 여기서는 리스트만 만들어 두면 된다.
    python3 - /tmp/claude-rt-cal-biz.json /tmp/claude-rt-cal-diary.json <<'PY' > "$CAL_CACHE.tmp" 2>/dev/null
import json, sys, time, datetime
ev = []
for a in sys.argv[1:]:
    try:
        ev += json.loads(open(a).read())
    except Exception:
        pass
now = time.time() * 1000
today = datetime.date.today()
def not_over(e):
    # 종일: 마지막 날짜가 오늘 이후면 유지 / 시간지정: 아직 안 끝났으면(end_at>now) 유지
    if e.get('all_day'):
        last = max(e.get('start_at') or 0, e.get('end_at') or 0)
        return datetime.datetime.fromtimestamp(last / 1000).date() >= today
    return (e.get('end_at') or 0) > now
fut = sorted((e for e in ev if not_over(e)), key=lambda e: e.get('start_at') or 0)
out = [{'title': (e.get('title') or '').strip(),
        'start_at': e.get('start_at') or 0,
        'end_at': e.get('end_at') or 0,
        'all_day': bool(e.get('all_day'))} for e in fut[:20]]
print(json.dumps(out, ensure_ascii=False))
PY
    if [ -s "$CAL_CACHE.tmp" ]; then mv "$CAL_CACHE.tmp" "$CAL_CACHE"; else rm -f "$CAL_CACHE.tmp"; fi
}

update_ver() {
    local v
    v=$(curl -s --max-time 8 "https://registry.npmjs.org/@anthropic-ai/claude-code/latest" 2>/dev/null \
        | jq -r '.version // empty' 2>/dev/null)
    [ -n "$v" ] && printf '%s' "$v" > "$VER_CACHE"
}

# ---------- 백그라운드 갱신 모드 (자기 자신을 재호출) ----------
case "$1" in
    __fx)  update_fx;  rm -f /tmp/claude-rt-fx.lock;  exit 0 ;;
    __cal) update_cal; rm -f /tmp/claude-rt-cal.lock; exit 0 ;;
    __ver) update_ver; rm -f /tmp/claude-rt-ver.lock; exit 0 ;;
esac

# ---------- 헬퍼 ----------
is_stale() {  # file ttl  → 0(stale)이면 갱신 필요
    [ ! -f "$1" ] && return 0
    local age=$(( now_s - $(stat -f %m "$1" 2>/dev/null || echo 0) ))
    [ "$age" -ge "$2" ]
}

trigger() {  # name  → 백그라운드 갱신, lock으로 중복 방지
    local lock="/tmp/claude-rt-$1.lock"
    if [ -f "$lock" ]; then
        local lage=$(( now_s - $(stat -f %m "$lock" 2>/dev/null || echo 0) ))
        [ "$lage" -lt 90 ] && return   # 90초 내 진행 중이면 skip
    fi
    touch "$lock"
    nohup "$0" "__$1" >/dev/null 2>&1 &
}

# ---------- stale 항목 백그라운드 갱신 트리거 ----------
is_stale "$FX_CACHE"  "$FX_TTL"  && trigger fx
is_stale "$CAL_CACHE" "$CAL_TTL" && trigger cal
is_stale "$VER_CACHE" "$VER_TTL" && trigger ver

# ---------- 현재 캐시값을 통합 JSON으로 출력 ----------
read_json() { if [ -s "$1" ] && jq -e . "$1" >/dev/null 2>&1; then cat "$1"; else echo '{}'; fi; }
FX=$(read_json "$FX_CACHE")
VER=$(cat "$VER_CACHE" 2>/dev/null | tr -d '[:space:]')

# 캘린더는 '렌더 시점'에 캐시 리스트에서 아직 안 끝난 가장 이른 일정을 다시 고른다.
# → 캐시 재생성(TTL)을 기다리지 않아도, 끝난 일정은 다음 status line 갱신에서 바로 사라진다.
CAL=$(python3 - "$CAL_CACHE" <<'PY' 2>/dev/null
import json, sys, time, datetime
try:
    ev = json.load(open(sys.argv[1]))
except Exception:
    ev = []
if not isinstance(ev, list):   # 구버전 캐시({title,when}) 방어
    ev = []
now = time.time() * 1000
today = datetime.date.today()
def not_over(e):
    if not isinstance(e, dict):
        return False
    if e.get('all_day'):
        last = max(e.get('start_at') or 0, e.get('end_at') or 0)
        return datetime.datetime.fromtimestamp(last / 1000).date() >= today
    return (e.get('end_at') or 0) > now
fut = sorted((e for e in ev if not_over(e)), key=lambda e: e.get('start_at') or 0)
if not fut:
    print(json.dumps({'title': '', 'when': ''})); sys.exit()
e = fut[0]
dt = datetime.datetime.fromtimestamp((e.get('start_at') or 0) / 1000)
t = (e.get('title') or '').strip()
if len(t) > 22:
    t = t[:21] + '…'
when = f"{dt.month}/{dt.day}" if e.get('all_day') else f"{dt.month}/{dt.day} {dt.hour:02d}:{dt.minute:02d}"
print(json.dumps({'title': t, 'when': when}, ensure_ascii=False))
PY
)
echo "$CAL" | jq -e . >/dev/null 2>&1 || CAL='{}'

jq -n --argjson fx "$FX" --argjson cal "$CAL" --arg ver "$VER" '{
    usd_krw:    ($fx.usd_krw // ""),
    jpy100_krw: ($fx.jpy100_krw // ""),
    cal_title:  ($cal.title // ""),
    cal_when:   ($cal.when // ""),
    latest_ver: $ver
}'
