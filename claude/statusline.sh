#!/bin/bash
# Claude Code Status Line - Colorful Version

input=$(cat)


# ============================================
# 🔔 Context 알림 설정
# 아래 숫자들을 변경하면 알림 트리거 퍼센트가 바뀝니다
# ============================================
ALERT_THRESHOLD_1=80   # 첫 번째 알림 (⚠️ 주의)
ALERT_THRESHOLD_2=90   # 두 번째 알림 (🚨 긴급)
# ============================================

# ANSI Colors
RESET='\033[0m'
BOLD='\033[1m'

# Bright colors
BRIGHT_GREEN='\033[92m'
BRIGHT_YELLOW='\033[93m'
BRIGHT_MAGENTA='\033[95m'
BRIGHT_CYAN='\033[96m'
RED='\033[31m'
WHITE='\033[37m'

# Extract values from JSON
MODEL=$(echo "$input" | jq -r '.model.display_name // "Unknown"')
PROJECT_DIR=$(echo "$input" | jq -r '.workspace.project_dir // "."')
PROJECT_NAME=$(basename "$PROJECT_DIR")
COST=$(echo "$input" | jq -r '.cost.total_cost_usd // 0')
DURATION_MS=$(echo "$input" | jq -r '.cost.total_duration_ms // 0')
LINES_ADDED=$(echo "$input" | jq -r '.cost.total_lines_added // 0')

# Rate limits (5-hour and 7-day) - fetch from API with caching
USAGE_DATA=$(~/.claude/scripts/fetch-usage.sh 2>/dev/null)
RATE_LIMIT_5H=$(echo "$USAGE_DATA" | jq -r '.five_hour // empty')
RATE_LIMIT_7D=$(echo "$USAGE_DATA" | jq -r '.seven_day // empty')
RATE_LIMIT_SONNET=$(echo "$USAGE_DATA" | jq -r '.seven_day_sonnet // empty')
RESET_5H=$(echo "$USAGE_DATA" | jq -r '.five_hour_reset // empty')
RESET_7D=$(echo "$USAGE_DATA" | jq -r '.seven_day_reset // empty')
RESET_SONNET=$(echo "$USAGE_DATA" | jq -r '.seven_day_sonnet_reset // empty')
SCOPED_MODEL_NAME=$(echo "$USAGE_DATA" | jq -r '.scoped_model_name // empty')
SCOPED_MODEL_PCT=$(echo "$USAGE_DATA" | jq -r '.scoped_model_pct // empty')
SCOPED_MODEL_RESET=$(echo "$USAGE_DATA" | jq -r '.scoped_model_reset // empty')
EXTRA_ENABLED=$(echo "$USAGE_DATA" | jq -r '.extra_usage_enabled // false')
EXTRA_LIMIT=$(echo "$USAGE_DATA" | jq -r '.extra_usage_limit // empty')
EXTRA_USED=$(echo "$USAGE_DATA" | jq -r '.extra_usage_used // empty')
EXTRA_PCT=$(echo "$USAGE_DATA" | jq -r '.extra_usage_pct // empty')

# Function to format UTC ISO time to local time
# Usage: format_reset_time "UTC_TIME" [full]
#   - Without "full": shows time only if same day, date+time otherwise
#   - With "full": always shows date+time
format_reset_time() {
    local utc_time="$1"
    local show_full="$2"
    [ -z "$utc_time" ] || [ "$utc_time" = "null" ] && return
    # Convert UTC to Unix timestamp, then to local time
    local utc_clean="${utc_time%%.*}Z"  # Remove fractional seconds, add Z for UTC
    local unix_ts=$(LC_ALL=C date -j -u -f "%Y-%m-%dT%H:%M:%SZ" "$utc_clean" "+%s" 2>/dev/null)
    [ -z "$unix_ts" ] && return
    # Round to nearest hour (add 30 minutes = 1800 seconds)
    unix_ts=$((unix_ts + 1800))
    # Format to local time
    local hour=$(LC_ALL=C date -j -f "%s" "$unix_ts" "+%I" 2>/dev/null | sed 's/^0//')
    local ampm=$(LC_ALL=C date -j -f "%s" "$unix_ts" "+%p" 2>/dev/null | tr '[:upper:]' '[:lower:]')
    local month=$(LC_ALL=C date -j -f "%s" "$unix_ts" "+%m" 2>/dev/null | sed 's/^0//')
    local day=$(LC_ALL=C date -j -f "%s" "$unix_ts" "+%d" 2>/dev/null | sed 's/^0//')
    # If "full" mode or different day, show date+time
    local today=$(date "+%m/%d")
    local reset_date=$(LC_ALL=C date -j -f "%s" "$unix_ts" "+%m/%d" 2>/dev/null)
    if [ "$show_full" = "full" ] || [ "$today" != "$reset_date" ]; then
        echo "${month}/${day} ${hour}${ampm}"
    else
        echo "${hour}${ampm}"
    fi
}

# Context usage - 모든 토큰을 직접 합산하여 정확한 퍼센트 계산
CONTEXT_SIZE=$(echo "$input" | jq -r '.context_window.context_window_size // 0')
USAGE=$(echo "$input" | jq '.context_window.current_usage // null')

# Cumulative session totals
TOTAL_INPUT=$(echo "$input" | jq -r '.context_window.total_input_tokens // 0')
TOTAL_OUTPUT=$(echo "$input" | jq -r '.context_window.total_output_tokens // 0')

if [ "$USAGE" != "null" ] && [ "$CONTEXT_SIZE" != "0" ]; then
    INPUT_TOKENS=$(echo "$USAGE" | jq '.input_tokens // 0')
    OUTPUT_TOKENS=$(echo "$USAGE" | jq '.output_tokens // 0')
    CACHE_CREATE=$(echo "$USAGE" | jq '.cache_creation_input_tokens // 0')
    CACHE_READ=$(echo "$USAGE" | jq '.cache_read_input_tokens // 0')

    CURRENT_TOKENS=$((INPUT_TOKENS + OUTPUT_TOKENS + CACHE_CREATE + CACHE_READ))
    PERCENT=$((CURRENT_TOKENS * 100 / CONTEXT_SIZE))

    # Input-only tokens (for 200K billing threshold)
    INPUT_ONLY_TOKENS=$((INPUT_TOKENS + CACHE_CREATE + CACHE_READ))
    BILLING_THRESHOLD=200000
    INPUT_PCT=$((INPUT_ONLY_TOKENS * 100 / BILLING_THRESHOLD))

    # Cache efficiency: cache_read / (input_tokens + cache_read) * 100
    CACHE_DENOM=$((INPUT_TOKENS + CACHE_READ))
    if [ "$CACHE_DENOM" -gt 0 ]; then
        CACHE_HIT_PCT=$((CACHE_READ * 100 / CACHE_DENOM))
    else
        CACHE_HIT_PCT=0
    fi
else
    # fallback: current_usage가 없으면 기존 방식 사용
    PERCENT=$(echo "$input" | jq -r '.context_window.used_percentage // 0')
    CURRENT_TOKENS=0
    INPUT_ONLY_TOKENS=0
    INPUT_PCT=0
    CACHE_HIT_PCT=0
    CACHE_READ=0
fi

# Format token counts as K (thousands)
format_k() {
    local n=$1
    if [ "$n" -ge 1000 ]; then
        printf "%.1fk" "$(echo "scale=1; $n / 1000" | bc 2>/dev/null || echo 0)"
    else
        echo "${n}"
    fi
}

CURRENT_TOKENS_FMT=$(format_k "$CURRENT_TOKENS")
TOTAL_IN_FMT=$(format_k "$TOTAL_INPUT")
TOTAL_OUT_FMT=$(format_k "$TOTAL_OUTPUT")
INPUT_ONLY_FMT=$(format_k "$INPUT_ONLY_TOKENS")

# Input token billing indicator color
if [ "$INPUT_PCT" -lt 50 ]; then
    INPUT_COLOR="${BRIGHT_GREEN}"
    INPUT_ICON="🟢"
elif [ "$INPUT_PCT" -lt 80 ]; then
    INPUT_COLOR="${BRIGHT_YELLOW}"
    INPUT_ICON="🟡"
elif [ "$INPUT_PCT" -le 100 ]; then
    INPUT_COLOR="${RED}"
    INPUT_ICON="🔴"
else
    INPUT_COLOR="\033[91m"  # bright red
    INPUT_ICON="🔥"
fi

# ============================================
# 🔔 Context 알림 체크
# ============================================
# 세션 식별용
TRANSCRIPT_PATH=$(echo "$input" | jq -r '.transcript_path // ""')
SESSION_ID=$(echo "$input" | jq -r '.session_id // ""')

if [ -n "$TRANSCRIPT_PATH" ]; then
    SESSION_HASH=$(echo "$TRANSCRIPT_PATH" | md5 | cut -c1-8)
    ALERT_FILE_1="/tmp/claude-context-alert-${SESSION_HASH}-${ALERT_THRESHOLD_1}"
    ALERT_FILE_2="/tmp/claude-context-alert-${SESSION_HASH}-${ALERT_THRESHOLD_2}"

    # 대화명 결정 (우선순위: customName > preview > 프로젝트명)
    SESSION_TITLE=""
    if [ -n "$SESSION_ID" ]; then
        # 1. customName 확인
        if [ -f ~/.claude/session-names.json ]; then
            SESSION_TITLE=$(jq -r --arg id "$SESSION_ID" '.[$id] // ""' ~/.claude/session-names.json 2>/dev/null)
        fi
        # 2. customName 없으면 preview 사용
        if [ -z "$SESSION_TITLE" ] && [ -f ~/.claude/session-previews.json ]; then
            SESSION_TITLE=$(jq -r --arg id "$SESSION_ID" '.[$id] // ""' ~/.claude/session-previews.json 2>/dev/null)
        fi
    fi
    # 3. 둘 다 없으면 프로젝트명
    [ -z "$SESSION_TITLE" ] && SESSION_TITLE="$PROJECT_NAME"

    # 첫 번째 임계값 (80%) 알림
    if [ "$PERCENT" -ge "$ALERT_THRESHOLD_1" ] && [ ! -f "$ALERT_FILE_1" ]; then
        touch "$ALERT_FILE_1"
        osascript -e "display notification \"Context ${PERCENT}% | /smart-handoff 준비\" with title \"⚠️ ${SESSION_TITLE}\" sound name \"Glass\"" &>/dev/null &
    fi

    # 두 번째 임계값 (90%) 알림
    if [ "$PERCENT" -ge "$ALERT_THRESHOLD_2" ] && [ ! -f "$ALERT_FILE_2" ]; then
        touch "$ALERT_FILE_2"
        osascript -e "display notification \"Context ${PERCENT}%! 지금 /smart-handoff 실행\" with title \"🚨 ${SESSION_TITLE}\" sound name \"Sosumi\"" &>/dev/null &
    fi

    # 임계값 미만으로 내려가면 알림 리셋
    [ "$PERCENT" -lt "$ALERT_THRESHOLD_1" ] && rm -f "$ALERT_FILE_1" 2>/dev/null
    [ "$PERCENT" -lt "$ALERT_THRESHOLD_2" ] && rm -f "$ALERT_FILE_2" 2>/dev/null
fi
# ============================================

# Duration in minutes
DURATION_MINS=$((DURATION_MS / 60000))

# Format cost to 3 decimal places
COST_FMT=$(printf "%.3f" "$COST")

# Create progress bar (10 segments)
BAR_WIDTH=10
FILLED=$((PERCENT * BAR_WIDTH / 100))
EMPTY=$((BAR_WIDTH - FILLED))

PROGRESS_BAR=""
for ((i=0; i<FILLED; i++)); do
    PROGRESS_BAR="${PROGRESS_BAR}█"
done
for ((i=0; i<EMPTY; i++)); do
    PROGRESS_BAR="${PROGRESS_BAR}░"
done

# Choose colors based on usage
if [ "$PERCENT" -lt 50 ]; then
    BAR_COLOR="${BRIGHT_GREEN}"
    PCT_COLOR="${BRIGHT_GREEN}"
elif [ "$PERCENT" -lt 80 ]; then
    BAR_COLOR="${BRIGHT_YELLOW}"
    PCT_COLOR="${BRIGHT_YELLOW}"
else
    BAR_COLOR="${RED}"
    PCT_COLOR="${RED}"
fi

# Rate limit color function
rate_limit_color() {
    local pct=$1
    if [ "$pct" -lt 50 ]; then
        echo "${BRIGHT_GREEN}"
    elif [ "$pct" -lt 80 ]; then
        echo "${BRIGHT_YELLOW}"
    else
        echo "${RED}"
    fi
}

# Mini progress bar function (5 segments)
mini_progress_bar() {
    local pct=$1
    local width=5
    local filled=$((pct * width / 100))
    [ "$filled" -gt "$width" ] && filled=$width
    local empty=$((width - filled))
    local bar=""
    for ((i=0; i<filled; i++)); do bar="${bar}▓"; done
    for ((i=0; i<empty; i++)); do bar="${bar}░"; done
    echo "$bar"
}

# Output colorful status line
printf "${BOLD}${BRIGHT_MAGENTA}[${MODEL}]${RESET} "
printf "📁 ${BOLD}${BRIGHT_YELLOW}${PROJECT_NAME}${RESET} "
printf "${BAR_COLOR}${PROGRESS_BAR}${RESET} "
printf "${PCT_COLOR}${PERCENT}%%${RESET}"
if [ "$CURRENT_TOKENS" -gt 0 ]; then
    printf " ${WHITE}(${RESET}${BRIGHT_CYAN}${CURRENT_TOKENS_FMT}${RESET}${WHITE})${RESET}"
fi
printf " ${WHITE}|${RESET} "
printf "💰 ${BRIGHT_GREEN}\$${COST_FMT}${RESET}\n"

# Second line: token usage summary + rate limits
DIM='\033[2m'
SECOND_LINE_STARTED=0

# Rate limits with icons, progress bars, and reset times
if [ -n "$RATE_LIMIT_5H" ] && [ -n "$RATE_LIMIT_7D" ]; then
    RATE_5H_INT=$(printf "%.0f" "$RATE_LIMIT_5H" 2>/dev/null || echo "0")
    RATE_7D_INT=$(printf "%.0f" "$RATE_LIMIT_7D" 2>/dev/null || echo "0")
    RATE_5H_COLOR=$(rate_limit_color "$RATE_5H_INT")
    RATE_7D_COLOR=$(rate_limit_color "$RATE_7D_INT")

    # Progress bars
    BAR_5H=$(mini_progress_bar "$RATE_5H_INT")
    BAR_7D=$(mini_progress_bar "$RATE_7D_INT")

    # Format reset times (5H: time only if today, 7D/Sonnet: always full date+time)
    RESET_5H_FMT=$(format_reset_time "$RESET_5H")
    RESET_7D_FMT=$(format_reset_time "$RESET_7D" "full")

    # Separator if token info was printed
    [ "$SECOND_LINE_STARTED" -eq 1 ] && printf " ${WHITE}│${RESET} "

    # 🕐 5H section
    printf "🕐 ${RATE_5H_COLOR}${BAR_5H} ${RATE_5H_INT}%%${RESET}"
    [ -n "$RESET_5H_FMT" ] && printf "${DIM}→${RESET_5H_FMT}${RESET}"

    printf " ${WHITE}│${RESET} "

    # 📆 7D section
    printf "📆 ${RATE_7D_COLOR}${BAR_7D} ${RATE_7D_INT}%%${RESET}"
    [ -n "$RESET_7D_FMT" ] && printf "${DIM}→${RESET_7D_FMT}${RESET}"

    # 🪶 Sonnet section (if available)
    if [ -n "$RATE_LIMIT_SONNET" ]; then
        RATE_SONNET_INT=$(printf "%.0f" "$RATE_LIMIT_SONNET" 2>/dev/null || echo "0")
        RATE_SONNET_COLOR=$(rate_limit_color "$RATE_SONNET_INT")
        BAR_SONNET=$(mini_progress_bar "$RATE_SONNET_INT")
        RESET_SONNET_FMT=$(format_reset_time "$RESET_SONNET" "full")
        printf " ${WHITE}│${RESET} "
        printf "🪶 ${RATE_SONNET_COLOR}${BAR_SONNET} ${RATE_SONNET_INT}%%${RESET}"
        [ -n "$RESET_SONNET_FMT" ] && printf "${DIM}→${RESET_SONNET_FMT}${RESET}"
    fi

    # 📖 모델별 주간 한도 section (예: Fable 5 전용 게이지)
    if [ -n "$SCOPED_MODEL_PCT" ]; then
        SCOPED_PCT_INT=$(printf "%.0f" "$SCOPED_MODEL_PCT" 2>/dev/null || echo "0")
        SCOPED_COLOR=$(rate_limit_color "$SCOPED_PCT_INT")
        BAR_SCOPED=$(mini_progress_bar "$SCOPED_PCT_INT")
        RESET_SCOPED_FMT=$(format_reset_time "$SCOPED_MODEL_RESET" "full")
        [ -z "$SCOPED_MODEL_NAME" ] && SCOPED_MODEL_NAME="Model"
        printf " ${WHITE}│${RESET} "
        printf "📖 ${BOLD}${SCOPED_MODEL_NAME}${RESET} ${SCOPED_COLOR}${BAR_SCOPED} ${SCOPED_PCT_INT}%%${RESET}"
        [ -n "$RESET_SCOPED_FMT" ] && printf "${DIM}→${RESET_SCOPED_FMT}${RESET}"
    fi
    SECOND_LINE_STARTED=1
fi

# 💳 Extra usage section
if [ "$EXTRA_ENABLED" = "true" ] && [ -n "$EXTRA_LIMIT" ] && [ "$EXTRA_LIMIT" != "null" ]; then
    EXTRA_PCT_INT=$(printf "%.0f" "$EXTRA_PCT" 2>/dev/null || echo "0")
    EXTRA_USED_DOLLARS=$(echo "scale=2; $EXTRA_USED / 100" | bc 2>/dev/null || echo "0")
    EXTRA_LIMIT_DOLLARS=$(echo "scale=0; $EXTRA_LIMIT / 100" | bc 2>/dev/null || echo "0")
    EXTRA_COLOR=$(rate_limit_color "$EXTRA_PCT_INT")
    BAR_EXTRA=$(mini_progress_bar "$EXTRA_PCT_INT")

    [ "$SECOND_LINE_STARTED" -eq 1 ] && printf " ${WHITE}│${RESET} "
    printf "💳 ${EXTRA_COLOR}${BAR_EXTRA} \$${EXTRA_USED_DOLLARS}/\$${EXTRA_LIMIT_DOLLARS}${RESET}"
    SECOND_LINE_STARTED=1
fi

[ "$SECOND_LINE_STARTED" -eq 1 ] && printf "\n"

# ============================================
# 🌐 세 번째 줄: 실시간 정보 (환율 · 다음 일정 · CC 새 버전)
#   데이터는 ~/.claude/scripts/fetch-realtime.sh 가 캐시로 제공 (stale-while-revalidate)
# ============================================
RT=$(~/.claude/scripts/fetch-realtime.sh 2>/dev/null)
if [ -n "$RT" ]; then
    RT_USD=$(echo "$RT" | jq -r '.usd_krw // ""')
    RT_JPY=$(echo "$RT" | jq -r '.jpy100_krw // ""')
    RT_CAL_T=$(echo "$RT" | jq -r '.cal_title // ""')
    RT_CAL_W=$(echo "$RT" | jq -r '.cal_when // ""')
    RT_LATEST=$(echo "$RT" | jq -r '.latest_ver // ""')
    CUR_VER=$(echo "$input" | jq -r '.version // ""')

    THIRD_STARTED=0

    # 💵 환율
    if [ -n "$RT_USD" ]; then
        printf "💵 ${BRIGHT_GREEN}\$1=₩${RT_USD}${RESET}"
        [ -n "$RT_JPY" ] && printf " ${DIM}·${RESET} ${BRIGHT_GREEN}100¥=₩${RT_JPY}${RESET}"
        THIRD_STARTED=1
    fi

    # 📅 다음 캘린더 일정
    if [ -n "$RT_CAL_T" ]; then
        [ "$THIRD_STARTED" -eq 1 ] && printf " ${WHITE}│${RESET} "
        printf "📅 ${BRIGHT_CYAN}${RT_CAL_W}${RESET} ${BRIGHT_YELLOW}${RT_CAL_T}${RESET}"
        THIRD_STARTED=1
    fi

    # ⬆️ Claude Code 새 버전 (현재 != 최신일 때만)
    if [ -n "$RT_LATEST" ] && [ -n "$CUR_VER" ] && [ "$RT_LATEST" != "$CUR_VER" ]; then
        [ "$THIRD_STARTED" -eq 1 ] && printf " ${WHITE}│${RESET} "
        printf "⬆️  ${BRIGHT_MAGENTA}CC ${RT_LATEST}${RESET} ${DIM}(now ${CUR_VER})${RESET}"
        THIRD_STARTED=1
    fi

    [ "$THIRD_STARTED" -eq 1 ] && printf "\n"
fi
