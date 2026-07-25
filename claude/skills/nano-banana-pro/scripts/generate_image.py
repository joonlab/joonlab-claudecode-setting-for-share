# /// script
# dependencies = ["google-genai", "pillow"]
# ///
"""
Nano Banana Pro — image generation & editing via Gemini image models.
Reads API key from GEMINI_PAID_API_KEY environment variable.

Usage:
    uv run generate_image.py "prompt" -o output.png
    uv run generate_image.py "prompt" -o output.png --aspect-ratio 16:9 --size 4K
    uv run generate_image.py "prompt" -o output.png -i input.png --model pro
"""

import argparse
import base64
import io
import os
import sys
import time

from google import genai
from google.genai import types
from PIL import Image

VALID_ASPECT_RATIOS = [
    "1:1", "1:4", "1:8", "2:3", "3:2", "3:4",
    "4:1", "4:3", "4:5", "5:4", "8:1", "9:16", "16:9", "21:9",
]
VALID_SIZES = ["1K", "2K", "4K"]
MODELS = {
    "flash": "gemini-3.1-flash-image-preview",
    "pro": "gemini-3-pro-image-preview",
}
DEFAULT_MODEL = "flash"
MAX_RETRIES = 5


def generate_image(
    client: genai.Client,
    model: str,
    prompt: str,
    aspect_ratio: str,
    size: str,
    input_image_path: str | None = None,
):
    """Generate or edit an image. When input_image_path is provided, the model
    receives the existing image alongside the prompt (edit mode)."""
    if input_image_path:
        img = Image.open(input_image_path)
        contents = [img, prompt]
    else:
        contents = prompt

    return client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
            image_config=types.ImageConfig(
                aspect_ratio=aspect_ratio,
                image_size=size,
            ),
        ),
    )


def save_image(response, output_path: str) -> bool:
    """Extract and save the first image from the model response."""
    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("image/"):
            img_data = part.inline_data.data
            if isinstance(img_data, str):
                img_data = base64.b64decode(img_data)

            img = Image.open(io.BytesIO(img_data))
            w, h = img.size

            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            img.save(output_path)
            print(f"Saved: {output_path} ({w}x{h})")

            if hasattr(response, "usage_metadata") and response.usage_metadata:
                m = response.usage_metadata
                print(f"Tokens: prompt={m.prompt_token_count}, output={m.candidates_token_count}, total={m.total_token_count}")
            return True

    # No image — print text response if any
    for part in response.candidates[0].content.parts:
        if part.text:
            print(f"Text response: {part.text[:500]}")
    return False


def main():
    parser = argparse.ArgumentParser(
        description="Generate or edit images using Gemini image models",
    )
    parser.add_argument("prompt", help="Text prompt describing the image to generate or edit")
    parser.add_argument("-o", "--output", required=True, help="Output file path (e.g., output.png)")
    parser.add_argument(
        "--aspect-ratio", default="1:1", choices=VALID_ASPECT_RATIOS,
        help="Aspect ratio (default: 1:1)",
    )
    parser.add_argument(
        "--size", default="4K", choices=VALID_SIZES,
        help="Image size: 1K, 2K, or 4K (default: 4K). Must be uppercase.",
    )
    parser.add_argument(
        "-i", "--input", default=None,
        help="Input image path for editing. The model keeps the image intact and applies the prompt as an edit instruction.",
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, choices=list(MODELS.keys()),
        help=f"Model to use: flash (gemini-3.1-flash, default) or pro (gemini-3-pro). Flash is faster and more available; pro offers higher quality but may hit capacity limits.",
    )
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_PAID_API_KEY")
    if not api_key:
        print("Error: GEMINI_PAID_API_KEY environment variable not set.", file=sys.stderr)
        sys.exit(1)

    model_id = MODELS[args.model]
    client = genai.Client(api_key=api_key)
    mode = "Editing" if args.input else "Generating"

    print(f"Model: {model_id} | Size: {args.size} | Ratio: {args.aspect_ratio}")
    print(f"{mode} image...")

    for attempt in range(MAX_RETRIES):
        try:
            response = generate_image(client, model_id, args.prompt, args.aspect_ratio, args.size, args.input)
            if not save_image(response, args.output):
                print("Error: No image in response.", file=sys.stderr)
                sys.exit(1)
            break
        except Exception as e:
            err_str = str(e)
            if "503" in err_str and attempt < MAX_RETRIES - 1:
                wait = 2 ** (attempt + 1)
                print(f"503 error, retrying in {wait}s... (attempt {attempt + 1}/{MAX_RETRIES})")
                time.sleep(wait)
            else:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)


if __name__ == "__main__":
    main()
