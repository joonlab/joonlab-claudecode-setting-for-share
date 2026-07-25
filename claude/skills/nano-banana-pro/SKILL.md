---
name: nano-banana-pro
description: "Generate and edit images using Google Gemini image models (gemini-3.1-flash-image-preview by default, gemini-3-pro-image-preview optional). Use when the user requests AI image generation, text-to-image, image editing, or mentions keywords like: \"이미지 생성\", \"그림 그려줘\", \"image generate\", \"nano banana\", \"나노바나나\", \"gemini 이미지\", \"사진 만들어줘\", \"일러스트 생성\", \"이미지 편집\", \"이미지 수정\". Supports 1K/2K/4K resolution, 14 aspect ratios, image editing (pass an existing image + edit prompt), and auto-retry on 503 errors. Requires GEMINI_PAID_API_KEY environment variable."
---

# Nano Banana Pro

Generate and edit images via Gemini image models using `GEMINI_PAID_API_KEY` env var.

## Models

| Alias | Model ID | Notes |
|-------|----------|-------|
| `flash` (default) | `gemini-3.1-flash-image-preview` | Fast, reliable, good availability |
| `pro` | `gemini-3-pro-image-preview` | Higher quality, may hit 503 capacity limits during peak |

Use `flash` by default. Switch to `pro` only when the user explicitly requests higher quality or mentions "pro".

## Quick Start

```bash
# Text-to-image (default flash model)
uv run ~/.claude/skills/nano-banana-pro/scripts/generate_image.py "prompt" -o output.png

# Image editing (provide input image)
uv run ~/.claude/skills/nano-banana-pro/scripts/generate_image.py "edit instruction" -i input.png -o output.png

# Use pro model explicitly
uv run ~/.claude/skills/nano-banana-pro/scripts/generate_image.py "prompt" -o output.png --model pro
```

## Workflow

1. Construct a detailed English prompt from user's request
2. Determine aspect ratio (default `1:1`, use `16:9` for landscape, `9:16` for portrait)
3. If the user provides an existing image to modify, use `-i` flag for edit mode
4. Run `scripts/generate_image.py` with appropriate flags
5. Show the saved image path and resolution to user

## Script Usage

```bash
uv run scripts/generate_image.py "<prompt>" -o <output.png> [options]
```

| Flag | Values | Default |
|------|--------|---------|
| `--model` | `flash`, `pro` | `flash` |
| `--size` | `1K`, `2K`, `4K` (uppercase required) | `4K` |
| `--aspect-ratio` | `1:1` `2:3` `3:2` `3:4` `4:3` `4:5` `5:4` `9:16` `16:9` `21:9` `1:4` `4:1` `1:8` `8:1` | `1:1` |
| `-i`, `--input` | Path to input image for editing | None |

## Image Editing Mode

When `-i` is provided, the model receives the existing image alongside the prompt. This is useful for:
- Enhancing text quality in slides or infographics
- Modifying specific elements while keeping the rest intact
- Upscaling or restyling existing images

The edit prompt should describe what to change while specifying what to keep the same.

## Critical Notes

- **API key**: Read from `GEMINI_PAID_API_KEY` env var (must be set in shell profile)
- **Size param**: Must be uppercase `4K`, not `4k` — lowercase is rejected
- **Config**: Use `image_config=types.ImageConfig(aspect_ratio=..., image_size=...)` inside `GenerateContentConfig`
- **Modalities order**: `response_modalities=["TEXT", "IMAGE"]` (TEXT first)
- **4K output**: ~5504x3072 for 16:9, ~4096x4096 for 1:1
- **Auto-retry**: 503 errors are automatically retried up to 5 times with exponential backoff (2s, 4s, 8s, 16s, 32s)
- **Save location**: Default to `~/Downloads/` with descriptive filename and timestamp
