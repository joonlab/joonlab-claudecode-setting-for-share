"""Gemini Video Analysis skill — 공통 유틸 (Client, 가격, 비용 계산)."""
from __future__ import annotations

import os
import time
from datetime import datetime
from pathlib import Path

from google import genai


# ---- 모델 ID 매핑 ----
MODEL_ALIAS = {
    "pro": "gemini-3.1-pro-preview",
    "flash": "gemini-3-flash-preview",
    "flash-lite": "gemini-3.1-flash-lite-preview",
    "lite": "gemini-3.1-flash-lite-preview",
}

# 모델별 강점 (사용자 보고용)
MODEL_LABEL = {
    "gemini-3.1-pro-preview":          "🏆 Pro - 최고 품질, thinking 강함",
    "gemini-3-flash-preview":          "⚡ Flash - 균형 잡힌 속도/품질",
    "gemini-3.1-flash-lite-preview":   "🪶 Flash-Lite - 가장 빠르고 저렴",
}

# ---- 가격 (USD per 1M tokens, paid tier, 2026-05 기준) ----
# (input_rate, output_rate) — output_rate에 thinking 토큰 포함
PRICING_USD_PER_1M = {
    "gemini-3.1-pro-preview":           (2.00, 12.00),  # prompt ≤200k
    "gemini-3.1-pro-preview-large":     (4.00, 18.00),  # prompt >200k (자동 분기)
    "gemini-3-flash-preview":           (0.50,  3.00),
    "gemini-3.1-flash-lite-preview":    (0.25,  1.50),
}

KRW_PER_USD = 1500  # 환율 가정 (실시간 아님)


def resolve_model(model_arg: str) -> str:
    """alias('pro') → 전체 모델 ID. 이미 full ID면 그대로 반환."""
    if model_arg in MODEL_ALIAS:
        return MODEL_ALIAS[model_arg]
    return model_arg


def get_client() -> genai.Client:
    """환경변수에서 API 키 로딩 (유료 키 GEMINI_PAID_API_KEY 전용)."""
    api_key = os.environ.get("GEMINI_PAID_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_PAID_API_KEY 환경변수를 설정해야 합니다."
        )
    return genai.Client(api_key=api_key)


def estimate_cost(
    model_id: str,
    prompt_tokens: int,
    output_tokens: int,
    thoughts_tokens: int = 0,
) -> dict:
    """토큰 사용량 기반 비용 추정."""
    key = model_id
    if model_id.startswith("gemini-3.1-pro") and prompt_tokens > 200_000:
        key = "gemini-3.1-pro-preview-large"

    rates = PRICING_USD_PER_1M.get(key)
    if rates is None:
        return {
            "input_usd": 0.0, "output_usd": 0.0, "total_usd": 0.0,
            "total_krw": 0, "in_rate": 0.0, "out_rate": 0.0,
            "note": f"❓ 가격 정보 없음 ({model_id})",
        }
    in_rate, out_rate = rates
    input_usd = (prompt_tokens / 1_000_000) * in_rate
    output_usd = ((output_tokens + (thoughts_tokens or 0)) / 1_000_000) * out_rate
    total = input_usd + output_usd
    return {
        "input_usd": input_usd,
        "output_usd": output_usd,
        "total_usd": total,
        "total_krw": int(round(total * KRW_PER_USD)),
        "in_rate": in_rate,
        "out_rate": out_rate,
        "note": "",
    }


def format_cost(cost: dict) -> str:
    """비용 dict를 한 줄로."""
    if "정보 없음" in cost.get("note", ""):
        return cost["note"]
    return (
        f"${cost['total_usd']:.6f} (≈ {cost['total_krw']}원) "
        f"| in ${cost['input_usd']:.6f} + out ${cost['output_usd']:.6f}"
    )


def wait_for_active(client, file_obj, timeout: int = 300, poll: float = 2.0):
    """File API 업로드 파일이 ACTIVE 될 때까지 폴링."""
    print(f"⏳ 파일 처리 대기: {file_obj.name}")
    start = time.time()
    while True:
        f = client.files.get(name=file_obj.name)
        state = getattr(f.state, "name", str(f.state))
        if state == "ACTIVE":
            print(f"✅ 처리 완료 (소요: {time.time() - start:.1f}s)")
            return f
        if state == "FAILED":
            raise RuntimeError(f"파일 처리 실패: {file_obj.name}")
        if time.time() - start > timeout:
            raise TimeoutError(f"처리 타임아웃: {state}")
        time.sleep(poll)


def make_output_path(output_dir: str | Path, task: str, model_id: str) -> Path:
    """저장 경로 생성. {YYYYMMDD_HHMMSS}_{task}_{model_short}.md"""
    out_dir = Path(output_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    model_short = model_id.replace("gemini-", "").replace("-preview", "")
    return out_dir / f"{ts}_{task}_{model_short}.md"


def is_url(s: str) -> bool:
    return s.startswith(("http://", "https://"))
