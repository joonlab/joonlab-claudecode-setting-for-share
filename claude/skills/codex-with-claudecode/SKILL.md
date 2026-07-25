---
name: codex-with-claudecode
description: Call OpenAI Codex CLI (or ChatGPT CLI) from within Claude Code to leverage GPT models for cross-checking, code generation, or alternative perspectives. This skill should be used when the user requests to use Codex, ChatGPT, OpenAI, or GPT models from within Claude Code, or when cross-validation with another AI is needed. Triggers include "Codex한테 물어봐", "ChatGPT로 확인해봐", "GPT한테도 물어봐", "codex exec", or similar requests involving OpenAI models.
---

# Codex with Claude Code

Execute OpenAI Codex/ChatGPT CLI queries directly from Claude Code environment, with full session management and resume capabilities.

## Quick Start

### Simple Query

```bash
codex exec --skip-git-repo-check "질문 내용"
```

### Resume Previous Session (within Claude Code)

```bash
codex exec --skip-git-repo-check resume "<session-id>" "후속 질문"
```

## Execution Workflow

### Step 1: Execute Query

To run a Codex query, always use exec mode with the git repo bypass flag:

```bash
codex exec --skip-git-repo-check "질문 내용"
```

**Required flags:**
- `exec`: Non-interactive mode (Claude Code Bash is non-interactive)
- `--skip-git-repo-check`: Required when running outside git repositories

### Step 2: Capture Session ID

The output includes a session ID. **Always report this ID to the user:**

```
session id: 019b6da3-5947-77c1-b50e-84c2a39eeb7e
```

### Step 3: Convert Session for Terminal Access

Exec sessions do not appear in terminal resume list by default. To enable terminal access, run the conversion:

```bash
# Using the skill's conversion script
scripts/convert_exec_session.sh "<session-id>" "질문 요약"
```

Or manually:
```bash
SESSION_FILE=$(find ~/.codex/sessions -name "*<session-id>*.jsonl" | head -1)
sed -i '' 's/codex_exec/codex_cli_rs/g' "$SESSION_FILE"
sed -i '' 's/"source":"exec"/"source":"cli"/g' "$SESSION_FILE"
```

### Step 4: Provide Terminal Resume Command

After execution and conversion, **always provide the user with the exact terminal command** to continue the conversation:

```bash
cd <Claude Code 프로젝트 경로> && codex resume <session-id>
```

**Example output to user:**
```
Codex 실행 완료!

세션 ID: 019b6e30-1cdc-7391-85de-50c1b2efbcfa

터미널에서 이 대화를 이어가려면:
cd ~/my-project && codex resume 019b6e30-1cdc-7391-85de-50c1b2efbcfa
```

## Complete Workflow Example

When user asks "Codex한테 한국에 대해 글 써달라고 해봐":

```bash
# 1. Execute query
codex exec --skip-git-repo-check "한국에 대해 짧은 글을 작성해줘"
# Output: session id: 019b6e30-1cdc-7391-85de-50c1b2efbcfa

# 2. Convert session for terminal access
scripts/convert_exec_session.sh "019b6e30-1cdc-7391-85de-50c1b2efbcfa" "한국에 대한 글 작성"
```

Then report to user:
```
Codex 응답: [응답 내용]

세션 ID: 019b6e30-1cdc-7391-85de-50c1b2efbcfa

터미널에서 이 대화를 이어가려면:
cd ~ && codex resume 019b6e30-1cdc-7391-85de-50c1b2efbcfa
```

## Resume Within Claude Code

To continue a previous Codex conversation within Claude Code:

```bash
codex exec --skip-git-repo-check resume "<session-id>" "후속 질문"
```

**Benefits of resuming:**
- Token savings: 1000+ tokens → ~170 tokens
- Context preservation for multi-turn conversations

## Session Storage

| Item | Path |
|------|------|
| Session files | `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` |
| History index | `~/.codex/history.jsonl` |
| Config | `~/.codex/config.toml` |

### Session File Markers

| Field | Exec Mode (before conversion) | Interactive Mode (after conversion) |
|-------|-------------------------------|-------------------------------------|
| originator | `codex_exec` | `codex_cli_rs` |
| source | `exec` | `cli` |

## Finding Session Files

To find a specific session by keyword:

```bash
grep -l "키워드" ~/.codex/sessions/2025/12/30/*.jsonl
```

To get session ID from file:
```bash
# File: rollout-2025-12-30T16-36-45-019b6e30-1cdc-7391-85de-50c1b2efbcfa.jsonl
# Session ID: 019b6e30-1cdc-7391-85de-50c1b2efbcfa
```

## Common Errors

### "Not inside a trusted directory"

Always include `--skip-git-repo-check`:

```bash
# Wrong
codex exec "질문"

# Correct
codex exec --skip-git-repo-check "질문"
```

### Session Not Working in Terminal

Ensure both `originator` and `source` fields are converted. Run the conversion script or manual sed commands.

## Notes

- Default model: `gpt-5.2-codex` (or current default)
- Timeout: Default 2 minutes, max 10 minutes for Bash tool
- Claude Code Bash is non-interactive (`stdin is not a terminal`)
- **Always provide the terminal resume command to the user after execution**
