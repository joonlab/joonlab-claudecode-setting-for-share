#!/bin/bash
# Claude Code Usage API Fetcher with Caching
# Returns JSON with five_hour and seven_day utilization percentages

CACHE_FILE="/tmp/claude-usage-cache.json"
CACHE_TTL=120  # Cache for 2 minutes (in seconds)
CACHE_TTL_NULL_RESET=15  # 5h 리셋 시각이 null로 캐시된 경우: 새 윈도우 시작을 빨리 반영하도록 짧게

# Check if cache is still valid
if [ -f "$CACHE_FILE" ]; then
    CACHE_AGE=$(($(date +%s) - $(stat -f %m "$CACHE_FILE" 2>/dev/null || echo 0)))
    # 5h 윈도우가 비활성(리셋 시각 null)으로 캐시됐으면 짧은 TTL 적용
    EFFECTIVE_TTL=$CACHE_TTL
    if ! jq -e '.five_hour_reset != null' "$CACHE_FILE" &>/dev/null; then
        EFFECTIVE_TTL=$CACHE_TTL_NULL_RESET
    fi
    if [ "$CACHE_AGE" -lt "$EFFECTIVE_TTL" ]; then
        cat "$CACHE_FILE"
        exit 0
    fi
fi

# Fetch credentials from Keychain
CREDS=$(security find-generic-password -s "Claude Code-credentials" -w 2>/dev/null)
if [ -z "$CREDS" ]; then
    echo '{"error": "no_credentials"}'
    exit 1
fi

# Extract access token
ACCESS_TOKEN=$(echo "$CREDS" | jq -r '.claudeAiOauth.accessToken // empty')
if [ -z "$ACCESS_TOKEN" ]; then
    echo '{"error": "no_access_token"}'
    exit 1
fi

# Call the usage API
RESPONSE=$(curl -s --max-time 5 "https://api.anthropic.com/api/oauth/usage" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "anthropic-beta: oauth-2025-04-20" 2>/dev/null)

if [ -z "$RESPONSE" ]; then
    # Return cached data if API call fails
    # touch: 에러 시 mtime 갱신해서 다음 재시도를 TTL 뒤로 미룸 (API 연타 → rate limit 방지)
    if [ -f "$CACHE_FILE" ]; then
        touch "$CACHE_FILE"
        cat "$CACHE_FILE"
        exit 0
    fi
    echo '{"error": "api_call_failed"}'
    exit 1
fi

# Check for error in response
if echo "$RESPONSE" | jq -e '.error' &>/dev/null; then
    # Return cached data if API returns error
    if [ -f "$CACHE_FILE" ]; then
        touch "$CACHE_FILE"
        cat "$CACHE_FILE"
        exit 0
    fi
    echo "$RESPONSE"
    exit 1
fi

# Extract utilization values and save to cache
# scoped_model_*: limits[] 배열의 모델별 주간 한도 (예: Fable 5 전용 게이지)
OUTPUT=$(echo "$RESPONSE" | jq '
    (first(.limits[]? | select(.kind == "weekly_scoped" and .scope.model != null)) // null) as $scoped
    | {
    five_hour: (.five_hour.utilization // null),
    five_hour_reset: (.five_hour.resets_at // null),
    seven_day: (.seven_day.utilization // null),
    seven_day_reset: (.seven_day.resets_at // null),
    seven_day_sonnet: (.seven_day_sonnet.utilization // null),
    seven_day_sonnet_reset: (.seven_day_sonnet.resets_at // null),
    scoped_model_name: ($scoped.scope.model.display_name // null),
    scoped_model_pct: ($scoped.percent // null),
    scoped_model_reset: ($scoped.resets_at // null),
    extra_usage_enabled: (.extra_usage.is_enabled // false),
    extra_usage_limit: (.extra_usage.monthly_limit // null),
    extra_usage_used: (.extra_usage.used_credits // null),
    extra_usage_pct: (.extra_usage.utilization // null)
}')

echo "$OUTPUT" > "$CACHE_FILE"
echo "$OUTPUT"
