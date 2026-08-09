#!/bin/bash
# Fetch rate limit info from Anthropic API and cache it
# This script makes a minimal API call to get rate limit headers

CACHE_FILE=~/.claude/rate-limit-cache.json
CACHE_MAX_AGE=60  # Cache for 60 seconds

# Check if cache is still valid
if [ -f "$CACHE_FILE" ]; then
    CACHE_AGE=$(($(date +%s) - $(stat -f %m "$CACHE_FILE")))
    if [ "$CACHE_AGE" -lt "$CACHE_MAX_AGE" ]; then
        cat "$CACHE_FILE"
        exit 0
    fi
fi

# Try to get rate limit info via a minimal claude call
# Using --print with a simple prompt and capturing headers is tricky
# For now, we'll use a placeholder approach

# Check if there's a way to get this from debug output
RATE_INFO=$(claude --debug api -p "hi" --output-format json 2>&1 | grep -i "rate" | head -5)

if [ -n "$RATE_INFO" ]; then
    echo "$RATE_INFO" > "$CACHE_FILE"
    cat "$CACHE_FILE"
else
    # Fallback: return empty
    echo '{"5h": null, "7d": null}' > "$CACHE_FILE"
    cat "$CACHE_FILE"
fi
