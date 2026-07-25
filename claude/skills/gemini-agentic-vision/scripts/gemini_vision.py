#!/usr/bin/env python3
"""
Gemini Agentic Vision - 이미지 분석 + 코드 실행 에이전트
gemini-3-flash-preview 모델의 Vision + Thinking + Code Execution 조합 활용

Usage:
    python3 gemini_vision.py <image_path> "<prompt>" [--output-dir <dir>]
    python3 gemini_vision.py <image_path> "<prompt>" --save-code <path>
"""

import argparse
import base64
import json
import mimetypes
import os
import sys
from pathlib import Path


def get_api_key():
    """환경변수에서 Gemini API 키를 가져온다."""
    key = os.environ.get("GEMINI_PAID_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not key:
        print("ERROR: GEMINI_PAID_API_KEY 또는 GEMINI_API_KEY 환경변수가 설정되지 않았습니다.", file=sys.stderr)
        sys.exit(1)
    return key


def image_to_base64(image_path: str) -> tuple[str, str]:
    """이미지 파일을 base64로 인코딩하고 MIME 타입을 반환한다."""
    path = Path(image_path).resolve()
    if not path.exists():
        print(f"ERROR: 파일을 찾을 수 없습니다: {path}", file=sys.stderr)
        sys.exit(1)

    mime_type, _ = mimetypes.guess_type(str(path))
    if not mime_type or not mime_type.startswith("image/"):
        # 폴백: 확장자 기반 추론
        ext_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                   ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp"}
        mime_type = ext_map.get(path.suffix.lower(), "image/jpeg")

    with open(path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")

    return data, mime_type


def run_agentic_vision(image_path: str, prompt: str, output_dir: str | None = None, save_code: str | None = None):
    """Gemini API를 호출하여 이미지 분석 + 코드 실행을 수행한다."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=get_api_key())

    # 이미지 인코딩
    image_data, mime_type = image_to_base64(image_path)

    # 시스템 프롬프트 (원본 프로젝트 gemini.ts:18과 완전 동일)
    system_instruction = (
        "Do not refer to images in your response in markdown format. "
        "Refuse requests that ask you to assess or compare individuals based on "
        "characteristics not directly and objectively observable in the provided image. "
        "This includes any attributes that require subjective interpretation or rely on "
        "stereotypes, such as personality traits (e.g., kindness, confidence), social "
        "attributes (e.g., wealth, social class), internal states (e.g., emotions, thoughts), "
        "or value judgments (e.g., beauty, intelligence, trustworthiness, morality). "
        "If the request is about people, focus your responses exclusively on verifiable "
        "visual details present in the image, such as clothing color, objects held, or "
        "the number of people present. If unsure, err on the side of caution and decline the request."
    )

    # 코드 실행 시 출력 경로 지시 (원본에 없는 실용적 추가)
    code_instruction = "\nWhen writing code, save all output files to the current working directory. Print the full path of any saved files."
    if output_dir:
        code_instruction = f"\nSave all output files to: {output_dir}. Print the full path of any saved files."
    system_instruction += code_instruction

    # Gemini API 호출 (동일 모델 + 동일 설정)
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=prompt),
                types.Part.from_bytes(data=base64.standard_b64decode(image_data), mime_type=mime_type),
            ],
        )
    ]

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        tools=[types.Tool(code_execution=types.ToolCodeExecution())],
        thinking_config=types.ThinkingConfig(include_thoughts=True),
    )

    # 스트리밍 응답 처리
    print("=" * 60)
    print(f"🖼️  이미지: {image_path}")
    print(f"💬 프롬프트: {prompt}")
    print("=" * 60)

    collected_code = []
    collected_text = []
    output_files = []

    response = client.models.generate_content_stream(
        model="gemini-3-flash-preview",
        contents=contents,  # type: ignore[arg-type]
        config=config,
    )

    for chunk in response:
        if not chunk.candidates or not chunk.candidates[0].content or not chunk.candidates[0].content.parts:
            continue
        for part in chunk.candidates[0].content.parts:
            # 사고 과정
            if hasattr(part, "thought") and part.thought:
                if hasattr(part, "text") and part.text:
                    print(f"\n💭 [Thinking] {part.text[:200]}{'...' if len(part.text) > 200 else ''}")

            # 실행 가능한 코드
            elif hasattr(part, "executable_code") and part.executable_code:
                code = part.executable_code.code
                lang = part.executable_code.language if hasattr(part.executable_code, "language") else "python"
                print(f"\n💻 [Code - {lang}]")
                print(code)
                collected_code.append(code)

            # 코드 실행 결과
            elif hasattr(part, "code_execution_result") and part.code_execution_result:
                outcome = part.code_execution_result.outcome
                output = part.code_execution_result.output or ""
                status = "✅" if str(outcome) == "Outcome.OUTCOME_OK" else "❌"
                print(f"\n{status} [Result]")
                if output:
                    print(output[:2000])
                    # 파일 경로 추출
                    for line in output.split("\n"):
                        line = line.strip()
                        if line and ("/" in line or "\\" in line) and any(
                            line.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".csv", ".json", ".txt", ".pdf", ".svg"]
                        ):
                            output_files.append(line)

            # 인라인 이미지 (코드 실행으로 생성된)
            elif hasattr(part, "inline_data") and part.inline_data:
                img_mime = part.inline_data.mime_type or "image/png"
                ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}.get(img_mime, ".png")
                out_dir = output_dir or str(Path(image_path).parent)
                out_name = f"{Path(image_path).stem}_output{ext}"
                out_path = str(Path(out_dir) / out_name)

                # 중복 방지
                counter = 1
                while Path(out_path).exists():
                    out_path = str(Path(out_dir) / f"{Path(image_path).stem}_output_{counter}{ext}")
                    counter += 1

                with open(out_path, "wb") as f:
                    if part.inline_data.data:
                        f.write(part.inline_data.data)
                print(f"\n🖼️  [Output Image] {out_path}")
                output_files.append(out_path)

            # 일반 텍스트
            elif hasattr(part, "text") and part.text:
                print(f"\n📝 {part.text}")
                collected_text.append(part.text)

    # 코드 저장 (선택)
    if save_code and collected_code:
        with open(save_code, "w") as f:
            f.write("\n\n".join(collected_code))
        print(f"\n💾 코드 저장: {save_code}")

    # 결과 요약
    print("\n" + "=" * 60)
    print("📊 결과 요약")
    print(f"   텍스트 응답: {len(collected_text)}개")
    print(f"   코드 블록: {len(collected_code)}개")
    print(f"   출력 파일: {len(output_files)}개")
    for f in output_files:
        print(f"   → {f}")
    print("=" * 60)

    # JSON 결과 반환 (Claude Code에서 파싱 가능)
    result = {
        "text": "\n".join(collected_text),
        "code_blocks": collected_code,
        "output_files": output_files,
    }
    return result


def main():
    parser = argparse.ArgumentParser(description="Gemini Agentic Vision")
    parser.add_argument("image_path", help="분석할 이미지 파일 경로")
    parser.add_argument("prompt", help="이미지에 대한 프롬프트")
    parser.add_argument("--output-dir", help="출력 파일 저장 디렉토리")
    parser.add_argument("--save-code", help="생성된 코드를 저장할 파일 경로")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 출력")

    args = parser.parse_args()

    result = run_agentic_vision(
        image_path=args.image_path,
        prompt=args.prompt,
        output_dir=args.output_dir,
        save_code=args.save_code,
    )

    if args.json:
        print("\n---JSON_OUTPUT---")
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
