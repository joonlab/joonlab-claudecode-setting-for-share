#!/usr/bin/env python3
"""Gemini 3 Video Analysis CLI.

사용 예:
    # 기본 요약 (YouTube)
    python analyze.py "https://youtube.com/watch?v=..." \\
        --task summary --model flash --output-dir ~/Downloads/gemini-video-analysis

    # 로컬 파일 + 챕터 추출
    python analyze.py /path/to/video.mp4 --task chapters --model pro

    # 특정 구간 + 추론
    python analyze.py "<url>" --task clip --start 60s --end 180s --model pro

    # Q&A (사용자 질문 직접 전달)
    python analyze.py "<url>" --task qa --model pro \\
        --question "이 영상의 마케팅 메시지에서 가장 약한 부분은?"
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Literal

from google.genai import types
from pydantic import BaseModel, Field

from _common import (
    KRW_PER_USD,
    MODEL_LABEL,
    estimate_cost,
    format_cost,
    get_client,
    is_url,
    make_output_path,
    resolve_model,
    wait_for_active,
)
from prompts import get_task_config


# ============================================================
# Structured task용 Pydantic 스키마 (기본)
# 사용자가 별도 스키마 안 주면 이걸 사용
# ============================================================

class Highlight(BaseModel):
    timestamp: str = Field(description="MM:SS 형식")
    description: str = Field(description="한국어 1-2문장")
    importance: Literal["high", "medium", "low"]


class Entity(BaseModel):
    name: str
    type: Literal["person", "object", "location", "text", "graphic", "brand"]
    first_seen: str = Field(description="MM:SS")


class VideoAnalysis(BaseModel):
    """영상 구조화 분석 결과."""
    title_guess: str = Field(description="추정 제목 (한국어)")
    one_line_summary: str = Field(description="한 줄 요약 (80자 이내)")
    category: Literal[
        "education", "entertainment", "tutorial", "news",
        "documentary", "marketing", "vlog", "music",
        "product_demo", "ad", "ugc", "other",
    ]
    duration_estimate_seconds: int
    highlights: list[Highlight]
    entities: list[Entity]
    audio_summary: str = Field(description="오디오/내레이션 요약 (한국어)")
    visual_summary: str = Field(description="시각적 내용 요약 (한국어)")
    suggested_tags: list[str] = Field(description="태그 3-7개")


# ============================================================
# 영상 part 빌더
# ============================================================

def build_video_part(
    source: str,
    client,
    start: str | None = None,
    end: str | None = None,
    fps: float | None = None,
):
    """source(URL or 로컬 경로) → genai Part. clip/high-fps용 메타데이터 포함."""
    vmeta = None
    if start or end or fps:
        kwargs = {}
        if start:
            kwargs["start_offset"] = start
        if end:
            kwargs["end_offset"] = end
        if fps:
            kwargs["fps"] = fps
        vmeta = types.VideoMetadata(**kwargs)

    if is_url(source):
        return types.Part(
            file_data=types.FileData(file_uri=source),
            video_metadata=vmeta,
        ), None  # uploaded_file=None

    # 로컬 파일 → File API 업로드
    path = Path(source).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"영상 파일 없음: {path}")
    size_mb = path.stat().st_size / 1024 / 1024
    print(f"📤 File API 업로드: {path} ({size_mb:.2f}MB)")
    uploaded = client.files.upload(file=str(path))
    uploaded = wait_for_active(client, uploaded)
    return types.Part(
        file_data=types.FileData(
            file_uri=uploaded.uri,
            mime_type=getattr(uploaded, "mime_type", "video/mp4"),
        ),
        video_metadata=vmeta,
    ), uploaded


# ============================================================
# 메인 실행
# ============================================================

def run_analysis(args) -> None:
    model_id = resolve_model(args.model)
    task_cfg = get_task_config(args.task)
    client = get_client()

    print(f"🎬 영상: {args.source}")
    print(f"🤖 모델: {model_id} ({MODEL_LABEL.get(model_id, '')})")
    print(f"🎯 Task: {args.task} (temperature={task_cfg['temperature']})")
    if args.start or args.end:
        print(f"⏱️  구간: {args.start or '0s'} ~ {args.end or 'end'}")
    if args.fps:
        print(f"🎞️  FPS: {args.fps}")
    print()

    # ---- Part 빌드 ----
    video_part, uploaded_file = build_video_part(
        args.source,
        client,
        start=args.start,
        end=args.end,
        fps=args.fps,
    )

    # ---- User prompt 결정 ----
    if args.question:
        user_prompt = args.question
    else:
        user_prompt = task_cfg["user_prompt_default"]

    # ---- Config 빌드 ----
    config_kwargs = {
        "system_instruction": task_cfg["system"],
        "temperature": task_cfg["temperature"],
    }

    # thinking
    if task_cfg.get("thinking_budget") is not None:
        config_kwargs["thinking_config"] = types.ThinkingConfig(
            thinking_budget=task_cfg["thinking_budget"],
            include_thoughts=task_cfg.get("include_thoughts", False),
        )

    # structured task → JSON 모드 + schema
    if args.task == "structured":
        config_kwargs["response_mime_type"] = "application/json"
        config_kwargs["response_schema"] = VideoAnalysis

    # high-fps task → media_resolution HIGH
    if args.task == "high-fps":
        config_kwargs["media_resolution"] = types.MediaResolution.MEDIA_RESOLUTION_HIGH

    config = types.GenerateContentConfig(**config_kwargs)

    # ---- 실행 ----
    start_t = time.time()
    response = client.models.generate_content(
        model=model_id,
        contents=types.Content(parts=[video_part, types.Part(text=user_prompt)]),
        config=config,
    )
    elapsed = time.time() - start_t

    # ---- 결과 추출 ----
    if args.task == "structured":
        parsed: VideoAnalysis = response.parsed  # type: ignore[assignment]
        result_text = json.dumps(
            parsed.model_dump(), ensure_ascii=False, indent=2
        )
        display_text = f"```json\n{result_text}\n```"
    else:
        # qa task: thoughts와 answers 분리
        thoughts = []
        answers = []
        for part in response.candidates[0].content.parts:  # type: ignore[union-attr]
            if not getattr(part, "text", None):
                continue
            if getattr(part, "thought", False):
                thoughts.append(part.text)
            else:
                answers.append(part.text)

        if thoughts:
            display_text = (
                "## 🧠 모델 사고 요약\n\n" + "\n\n".join(thoughts) +
                "\n\n---\n\n## 📝 답변\n\n" + "\n".join(answers)
            )
        else:
            display_text = response.text or ""

    # ---- 토큰/비용 계산 ----
    um = response.usage_metadata
    p_tok = (getattr(um, "prompt_token_count", 0) or 0) if um else 0
    t_tok = (getattr(um, "thoughts_token_count", 0) or 0) if um else 0
    o_tok = (getattr(um, "candidates_token_count", 0) or 0) if um else 0
    total_tok = (getattr(um, "total_token_count", 0) or 0) if um else 0
    cost = estimate_cost(model_id, p_tok, o_tok, t_tok)

    # ---- 출력 (stdout) ----
    print("=" * 70)
    print(display_text)
    print("=" * 70)
    print(f"\n⏱️  소요: {elapsed:.2f}s")
    print(f"📊 토큰: prompt {p_tok} / thoughts {t_tok} / output {o_tok} / total {total_tok}")
    print(f"💰 비용: {format_cost(cost)}")

    # ---- 파일 저장 ----
    out_path = make_output_path(args.output_dir, args.task, model_id)
    md = (
        f"# Gemini Video Analysis\n\n"
        f"- **영상**: {args.source}\n"
        f"- **모델**: `{model_id}` — {MODEL_LABEL.get(model_id, '')}\n"
        f"- **Task**: `{args.task}` (temperature={task_cfg['temperature']})\n"
        f"- **소요**: {elapsed:.2f}s\n"
        f"- **토큰**: prompt {p_tok} / thoughts {t_tok} / output {o_tok} / total {total_tok}\n"
        f"- **비용**: ${cost['total_usd']:.6f} (≈ {cost['total_krw']}원) "
        f"@ 환율 {KRW_PER_USD}원/USD\n"
    )
    if args.start or args.end:
        md += f"- **구간**: {args.start or '0s'} ~ {args.end or 'end'}\n"
    if args.fps:
        md += f"- **FPS**: {args.fps}\n"
    if args.question:
        md += f"- **사용자 질문**: {args.question}\n"
    md += "\n---\n\n"
    md += display_text

    out_path.write_text(md, encoding="utf-8")
    print(f"\n💾 저장 완료 → {out_path}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Gemini 3 Video Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("source", help="YouTube URL 또는 로컬 영상 파일 경로")
    p.add_argument(
        "--task",
        default="summary",
        choices=["summary", "chapters", "structured", "clip", "qa", "high-fps"],
        help="분석 종류 (default: summary)",
    )
    p.add_argument(
        "--model",
        default="flash",
        help="모델 alias (pro/flash/flash-lite) 또는 전체 모델 ID (default: flash)",
    )
    p.add_argument(
        "--output-dir",
        default="~/Downloads/gemini-video-analysis",
        help="결과 markdown 저장 폴더 (default: ~/Downloads/gemini-video-analysis)",
    )
    p.add_argument(
        "--start",
        default=None,
        help="clip task용 시작 오프셋 (예: '60s', '1m30s')",
    )
    p.add_argument(
        "--end",
        default=None,
        help="clip task용 종료 오프셋",
    )
    p.add_argument(
        "--fps",
        type=float,
        default=None,
        help="high-fps task용 프레임 레이트 (기본 1.0, 5+ 권장)",
    )
    p.add_argument(
        "--question",
        default=None,
        help="qa task에서 사용자 질문을 직접 전달 (없으면 기본 깊이 분석 프롬프트)",
    )
    return p.parse_args()


def main() -> int:
    args = parse_args()
    try:
        run_analysis(args)
        return 0
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"❌ {type(e).__name__}: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    sys.exit(main())
