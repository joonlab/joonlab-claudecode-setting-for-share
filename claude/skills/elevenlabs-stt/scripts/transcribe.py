#!/usr/bin/env python3
"""
ElevenLabs Scribe API를 사용한 음성-텍스트 변환 스크립트

Usage:
    python3 transcribe.py <audio_file> [options]

Options:
    --language <code>   언어 코드 (예: ko, en, ja). 미지정 시 자동 감지
    --diarize           화자 분리 활성화
    --srt               SRT 자막 파일로 출력
    --output <path>     출력 파일 경로 (기본: 입력 파일과 같은 위치)

Examples:
    python3 transcribe.py /path/to/audio.mp3
    python3 transcribe.py /path/to/video.mp4 --language ko --diarize
    python3 transcribe.py /path/to/audio.wav --srt
"""

import argparse
import json
import os
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    print("Error: requests 라이브러리가 필요합니다.")
    print("설치: pip install requests")
    sys.exit(1)


API_URL = "https://api.elevenlabs.io/v1/speech-to-text"
MODEL_ID = "scribe_v2"


def get_api_key():
    """환경 변수에서 API 키를 가져온다."""
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        print("Error: ELEVENLABS_API_KEY 환경 변수가 설정되지 않았습니다.")
        sys.exit(1)
    return api_key


def format_timestamp_mm_ss(seconds: float) -> str:
    """초를 MM:SS 형식으로 변환한다."""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def format_timestamp(seconds: float) -> str:
    """초를 SRT 타임스탬프 형식으로 변환한다."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt(words: list, output_path: Path, max_chars: int = 80, max_duration: float = 5.0):
    """워드 데이터에서 SRT 자막 파일을 생성한다."""
    subtitles = []
    current_segment = []
    current_text = ""
    segment_start = None

    for word_data in words:
        if word_data.get("type") != "word":
            continue

        word = word_data.get("text", "")
        start = word_data.get("start", 0)
        end = word_data.get("end", 0)

        if segment_start is None:
            segment_start = start

        # 새 세그먼트 시작 조건: 글자 수 초과 또는 시간 초과
        if (len(current_text) + len(word) > max_chars or
            (end - segment_start) > max_duration):
            if current_text.strip():
                subtitles.append({
                    "start": segment_start,
                    "end": current_segment[-1].get("end", end) if current_segment else end,
                    "text": current_text.strip()
                })
            current_segment = []
            current_text = ""
            segment_start = start

        current_segment.append(word_data)
        current_text += word + " "

    # 마지막 세그먼트 추가
    if current_text.strip():
        subtitles.append({
            "start": segment_start,
            "end": current_segment[-1].get("end", 0) if current_segment else 0,
            "text": current_text.strip()
        })

    # SRT 파일 작성
    with open(output_path, "w", encoding="utf-8") as f:
        for i, sub in enumerate(subtitles, 1):
            f.write(f"{i}\n")
            f.write(f"{format_timestamp(sub['start'])} --> {format_timestamp(sub['end'])}\n")
            f.write(f"{sub['text']}\n\n")

    return len(subtitles)


def transcribe(
    audio_path: str,
    language_code: str = None,
    diarize: bool = False,
    output_srt: bool = False,
    output_path: str = None,
    keyterms: list = None,
    num_speakers: int = None,
    temperature: float = None,
    no_verbatim: bool = False,
    suffix: str = None,
) -> dict:
    """오디오 파일을 텍스트로 변환한다.

    keyterms: 업스트림 바이어싱용 용어 목록(정답 표기). ElevenLabs가 이 용어들을
              우선 인식하도록 유도해 고유명사/전문용어 오인식을 원천에서 줄인다.
              (scribe_v2 전용, 사용 시 +20% 과금)
    suffix:   출력 파일명에 붙일 접미사. 예: suffix="raw" → <name>.raw.txt
              (후처리 파이프라인에서 원본을 corrected와 분리 저장할 때 사용)
    """

    audio_path = Path(audio_path).expanduser().resolve()

    if not audio_path.exists():
        print(f"Error: 파일을 찾을 수 없습니다: {audio_path}")
        sys.exit(1)

    # 파일 크기 확인 (3GB 제한)
    file_size = audio_path.stat().st_size
    max_size = 3 * 1024 * 1024 * 1024  # 3GB
    if file_size > max_size:
        print(f"Error: 파일 크기가 3GB를 초과합니다: {file_size / (1024**3):.2f}GB")
        sys.exit(1)

    api_key = get_api_key()

    headers = {
        "xi-api-key": api_key
    }

    # multipart/form-data 준비
    data = {
        "model_id": MODEL_ID,
        "timestamps_granularity": "word",
        "diarize": str(diarize).lower(),
        "tag_audio_events": "true"
    }

    if language_code:
        data["language_code"] = language_code
    if num_speakers:
        data["num_speakers"] = str(num_speakers)
    if temperature is not None:
        data["temperature"] = str(temperature)
    if no_verbatim:
        data["no_verbatim"] = "true"
    # keyterms 는 배열 파라미터 — requests 는 multipart 에서 list 값을 동일 필드 반복으로 인코딩한다.
    if keyterms:
        data["keyterms"] = list(keyterms)

    print(f"파일 처리 중: {audio_path.name}")
    print(f"파일 크기: {file_size / (1024*1024):.2f}MB")
    print(f"옵션: language={language_code or 'auto'}, diarize={diarize}, "
          f"keyterms={len(keyterms) if keyterms else 0}개"
          f"{f', num_speakers={num_speakers}' if num_speakers else ''}")
    print()

    with open(audio_path, "rb") as f:
        files = {
            "file": (audio_path.name, f, "application/octet-stream")
        }

        print("ElevenLabs API 호출 중...", flush=True)
        # timeout: (connect=30s, read=900s) — 응답 없이 무한 대기하는 hang 방지
        response = requests.post(API_URL, headers=headers, data=data, files=files, timeout=(30, 900))

    if response.status_code != 200:
        print(f"Error: API 요청 실패 (status={response.status_code})")
        try:
            error_detail = response.json()
            print(f"상세: {json.dumps(error_detail, ensure_ascii=False, indent=2)}")
        except:
            print(f"응답: {response.text}")
        sys.exit(1)

    result = response.json()

    # 결과 처리
    text = result.get("text", "")
    words = result.get("words", [])
    language = result.get("language_code", "unknown")

    print(f"감지된 언어: {language}")
    print(f"변환 완료: {len(words)} words")
    print()

    # 출력 경로 결정
    if output_path:
        base_output = Path(output_path).expanduser().resolve()
    else:
        base_output = audio_path.with_suffix("")

    def _out(ext: str) -> Path:
        # suffix 가 있으면 <name>.<suffix>.<ext>, 없으면 <name>.<ext>
        stem = str(base_output)
        return Path(f"{stem}.{suffix}.{ext}" if suffix else f"{stem}.{ext}")

    # 텍스트 파일 저장
    txt_output = _out("txt")

    # 화자 분리된 경우 화자별로 구분하여 저장
    if diarize and words:
        lines = []
        current_speaker = None
        current_text = ""
        segment_start = None

        for word_data in words:
            if word_data.get("type") != "word":
                continue

            speaker = word_data.get("speaker_id", "unknown")
            word = word_data.get("text", "")
            start = word_data.get("start", 0)

            if speaker != current_speaker:
                if current_text.strip():
                    ts = format_timestamp_mm_ss(segment_start)
                    lines.append(f"[{ts}] [{current_speaker}] {current_text.strip()}")
                current_speaker = speaker
                current_text = word + " "
                segment_start = start
            else:
                current_text += word + " "

        if current_text.strip():
            ts = format_timestamp_mm_ss(segment_start)
            lines.append(f"[{ts}] [{current_speaker}] {current_text.strip()}")

        with open(txt_output, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    else:
        # 타임스탬프 포함하여 저장 (words 데이터 활용)
        if words:
            lines = []
            current_text = ""
            segment_start = None
            last_end = 0

            for word_data in words:
                if word_data.get("type") != "word":
                    continue

                word = word_data.get("text", "")
                start = word_data.get("start", 0)
                end = word_data.get("end", 0)

                if segment_start is None:
                    segment_start = start

                current_text += word + " "
                last_end = end

                # 30초 단위 또는 문장 종결 시 세그먼트 분리
                if (end - segment_start >= 30) or (word.rstrip().endswith(('.', '?', '!', '다.', '요.', '죠.', '고.', '니다.', '까요.'))):
                    if current_text.strip():
                        ts = format_timestamp_mm_ss(segment_start)
                        lines.append(f"[{ts}] {current_text.strip()}")
                    current_text = ""
                    segment_start = None

            if current_text.strip():
                ts = format_timestamp_mm_ss(segment_start)
                lines.append(f"[{ts}] {current_text.strip()}")

            with open(txt_output, "w", encoding="utf-8") as f:
                f.write("\n\n".join(lines))
        else:
            with open(txt_output, "w", encoding="utf-8") as f:
                f.write(text)

    print(f"텍스트 저장됨: {txt_output}")

    # SRT 파일 저장
    if output_srt and words:
        srt_output = _out("srt")
        subtitle_count = generate_srt(words, srt_output)
        print(f"SRT 저장됨: {srt_output} ({subtitle_count} 자막)")

    return result


def main():
    parser = argparse.ArgumentParser(
        description="ElevenLabs Scribe API를 사용한 음성-텍스트 변환",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s /path/to/audio.mp3
    %(prog)s /path/to/video.mp4 --language ko --diarize
    %(prog)s /path/to/audio.wav --srt
    %(prog)s /path/to/audio.m4a --language en --diarize --srt
        """
    )

    parser.add_argument("audio_file", help="변환할 오디오/비디오 파일 경로")
    parser.add_argument("--language", "-l", help="언어 코드 (예: ko, en, ja). 미지정 시 자동 감지")
    parser.add_argument("--diarize", "-d", action="store_true", help="화자 분리 활성화")
    parser.add_argument("--srt", "-s", action="store_true", help="SRT 자막 파일 생성")
    parser.add_argument("--output", "-o", help="출력 파일 경로 (확장자 제외)")
    parser.add_argument("--suffix", help="출력 파일명 접미사 (예: raw → <name>.raw.txt). 후처리 파이프라인용")
    parser.add_argument("--keyterms", help="쉼표구분 바이어싱 용어 (정답 표기 우선 인식). +20%% 과금")
    parser.add_argument("--keyterms-file", help="한 줄당 하나씩 바이어싱 용어가 든 파일")
    parser.add_argument("--num-speakers", type=int, help="최대 화자 수(1-32). 화자 분리 정확도 향상")
    parser.add_argument("--temperature", type=float, help="출력 무작위성(0-2). 0=결정적")
    parser.add_argument("--no-verbatim", action="store_true", help="필러/말더듬 업스트림 제거 (scribe_v2)")

    args = parser.parse_args()

    keyterms = []
    if args.keyterms:
        keyterms += [t.strip() for t in args.keyterms.split(",") if t.strip()]
    if args.keyterms_file:
        kf = Path(args.keyterms_file).expanduser()
        if kf.exists():
            keyterms += [ln.strip() for ln in kf.read_text(encoding="utf-8").splitlines() if ln.strip()]

    transcribe(
        audio_path=args.audio_file,
        language_code=args.language,
        diarize=args.diarize,
        output_srt=args.srt,
        output_path=args.output,
        keyterms=keyterms or None,
        num_speakers=args.num_speakers,
        temperature=args.temperature,
        no_verbatim=args.no_verbatim,
        suffix=args.suffix,
    )


if __name__ == "__main__":
    main()
