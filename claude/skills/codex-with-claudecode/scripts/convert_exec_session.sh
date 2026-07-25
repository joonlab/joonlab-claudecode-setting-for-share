#!/bin/bash
# convert_exec_session.sh
# Convert Codex exec session to interactive session for resume list visibility
#
# Usage: ./convert_exec_session.sh <session-id> "질문 요약"
#
# This script:
# 1. Finds the session file by ID
# 2. Changes originator: codex_exec → codex_cli_rs
# 3. Changes source: exec → cli
# 4. Registers session in ~/.codex/history.jsonl

set -e

SESSION_ID=$1
QUESTION_SUMMARY=$2

if [ -z "$SESSION_ID" ]; then
    echo "Usage: $0 <session-id> \"질문 요약\""
    echo "Example: $0 019b6da3-5947-77c1-b50e-84c2a39eeb7e \"What is 2+2?\""
    exit 1
fi

if [ -z "$QUESTION_SUMMARY" ]; then
    QUESTION_SUMMARY="(no summary)"
fi

# Find session file
CODEX_SESSIONS=~/.codex/sessions
SESSION_FILE=$(find "$CODEX_SESSIONS" -name "*${SESSION_ID}*.jsonl" 2>/dev/null | head -1)

if [ -z "$SESSION_FILE" ]; then
    echo "Error: Session file not found for ID: $SESSION_ID"
    echo "Searched in: $CODEX_SESSIONS"
    exit 1
fi

echo "Found session file: $SESSION_FILE"

# Check current originator
CURRENT_ORIGINATOR=$(grep -o '"originator":"[^"]*"' "$SESSION_FILE" | head -1)
echo "Current: $CURRENT_ORIGINATOR"

# 1. Change originator: codex_exec → codex_cli_rs
if grep -q '"originator":"codex_exec"' "$SESSION_FILE"; then
    sed -i '' 's/"originator":"codex_exec"/"originator":"codex_cli_rs"/g' "$SESSION_FILE"
    echo "✓ Changed originator to codex_cli_rs"
else
    echo "- originator already set to codex_cli_rs (or different value)"
fi

# 2. Change source: exec → cli
if grep -q '"source":"exec"' "$SESSION_FILE"; then
    sed -i '' 's/"source":"exec"/"source":"cli"/g' "$SESSION_FILE"
    echo "✓ Changed source to cli"
else
    echo "- source already set to cli (or different value)"
fi

# 3. Check if already in history.jsonl
HISTORY_FILE=~/.codex/history.jsonl
if grep -q "$SESSION_ID" "$HISTORY_FILE" 2>/dev/null; then
    echo "- Session already in history.jsonl"
else
    # Add to history.jsonl
    TIMESTAMP=$(date +%s)
    echo "{\"session_id\":\"$SESSION_ID\",\"ts\":$TIMESTAMP,\"text\":\"$QUESTION_SUMMARY\"}" >> "$HISTORY_FILE"
    echo "✓ Added to history.jsonl"
fi

echo ""
echo "Done! Session $SESSION_ID is now visible in 'codex resume --all'"
