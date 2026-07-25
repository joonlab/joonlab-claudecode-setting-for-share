---
name: raycast-script-command
description: ALWAYS use this skill when creating ANY new bash shell script (.sh file). This skill MUST be activated for ALL .sh file creation requests - no exceptions. Triggers include "make a shell script", "create .sh file", "write a bash script", "스크립트 만들어줘", "쉘스크립트 작성", or any request to create executable shell scripts.
---

# Raycast Script Command

## Overview

ALL bash shell scripts (.sh files) must include Raycast Script Command metadata headers. This is a mandatory requirement for every .sh file created, regardless of whether the user mentions Raycast.

**Default save location:** `~/scripts/` (unless user specifies a different path)

## Template

When creating any .sh file, always use this template structure:

```bash
#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title <title>
# @raycast.mode <mode>

# Optional parameters:
# @raycast.icon <icon>
# @raycast.packageName <packageName>

# Documentation:
# @raycast.description <description>
# @raycast.author joon_park
# @raycast.authorURL https://raycast.com/joon_park

# Script content here
```

## Parameter Reference

### Required Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| `schemaVersion` | Always `1` | `1` |
| `title` | Display name in Raycast | `Open Downloads` |
| `mode` | Output mode (see below) | `compact` |

### Mode Options

| Mode | Behavior |
|------|----------|
| `compact` | Shows inline result, closes after execution |
| `fullOutput` | Opens dedicated window with full output |
| `silent` | No visual feedback, runs in background |
| `inline` | Shows result inline in Raycast window |

### Optional Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `icon` | Emoji or icon path | None |
| `packageName` | Group name for organization | None |
| `argument1`, `argument2`, etc. | Input arguments | None |
| `argumentN.placeholder` | Placeholder text for argument | None |
| `argumentN.type` | Argument type: `text` or `dropdown` | `text` |
| `argumentN.optional` | Whether argument is optional | `false` |
| `needsConfirmation` | Show confirmation before running | `false` |
| `refreshTime` | Auto-refresh interval (for `inline` mode) | None |

### Documentation Parameters

| Parameter | Description |
|-----------|-------------|
| `description` | Brief explanation of what the script does |
| `author` | Author name (always use `joon_park`) |
| `authorURL` | Author profile URL (always use `https://raycast.com/joon_park`) |

## Examples

### Simple Command (compact mode)

```bash
#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Open Downloads
# @raycast.mode compact

# Optional parameters:
# @raycast.icon 📂
# @raycast.packageName Finder

# Documentation:
# @raycast.description Opens the Downloads folder in Finder
# @raycast.author joon_park
# @raycast.authorURL https://raycast.com/joon_park

open ~/Downloads
```

### Command with Arguments

```bash
#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Search Google
# @raycast.mode compact

# Optional parameters:
# @raycast.icon 🔍
# @raycast.packageName Web
# @raycast.argument1 { "type": "text", "placeholder": "Search query" }

# Documentation:
# @raycast.description Search Google for the given query
# @raycast.author joon_park
# @raycast.authorURL https://raycast.com/joon_park

open "https://www.google.com/search?q=${1// /+}"
```

### Full Output Mode

```bash
#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title System Info
# @raycast.mode fullOutput

# Optional parameters:
# @raycast.icon 💻
# @raycast.packageName System

# Documentation:
# @raycast.description Display detailed system information
# @raycast.author joon_park
# @raycast:authorURL https://raycast.com/joon_park

echo "=== System Information ==="
sw_vers
echo ""
echo "=== Hardware ==="
system_profiler SPHardwareDataType | grep -E "Model|Processor|Memory|Serial"
```

## Workflow

1. Determine the script's purpose and appropriate mode
2. Choose a descriptive title and relevant icon
3. Write the script content
4. Save to `~/scripts/<script-name>.sh` (default location)
5. Make executable: `chmod +x ~/scripts/<script-name>.sh`
