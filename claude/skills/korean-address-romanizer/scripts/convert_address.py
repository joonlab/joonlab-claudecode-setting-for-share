#!/usr/bin/env python3
"""
Korean Address to English (Romanized) Converter
국립국어원 로마자 표기법 기반 한국어 주소 영문 변환
"""

import re
import json
import unicodedata
from pathlib import Path

# Load region mapping
SCRIPT_DIR = Path(__file__).parent
MAPPING_FILE = SCRIPT_DIR.parent / "references" / "region_mapping.json"

with open(MAPPING_FILE, "r", encoding="utf-8") as f:
    MAPPING = json.load(f)


def normalize_korean(text: str) -> str:
    """Normalize Korean text to NFC form"""
    return unicodedata.normalize("NFC", text)


def decompose_hangul(char: str) -> tuple:
    """Decompose a single Hangul character into (initial, vowel, final)"""
    if not char or not ("가" <= char <= "힣"):
        return None

    code = ord(char) - 0xAC00
    initial = code // 588
    vowel = (code % 588) // 28
    final = code % 28

    INITIALS = ["ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ", "ㅆ",
                "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
    VOWELS = ["ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ", "ㅙ",
              "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ"]
    FINALS = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ",
              "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ",
              "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]

    return (INITIALS[initial], VOWELS[vowel], FINALS[final])


def romanize_syllable(char: str, next_char: str = None) -> str:
    """Convert a single Hangul syllable to romanized form"""
    decomposed = decompose_hangul(char)
    if not decomposed:
        return char

    initial, vowel, final = decomposed

    # Romanization mappings
    INITIAL_MAP = {
        "ㄱ": "g", "ㄲ": "kk", "ㄴ": "n", "ㄷ": "d", "ㄸ": "tt",
        "ㄹ": "r", "ㅁ": "m", "ㅂ": "b", "ㅃ": "pp", "ㅅ": "s",
        "ㅆ": "ss", "ㅇ": "", "ㅈ": "j", "ㅉ": "jj", "ㅊ": "ch",
        "ㅋ": "k", "ㅌ": "t", "ㅍ": "p", "ㅎ": "h"
    }

    VOWEL_MAP = {
        "ㅏ": "a", "ㅐ": "ae", "ㅑ": "ya", "ㅒ": "yae", "ㅓ": "eo",
        "ㅔ": "e", "ㅕ": "yeo", "ㅖ": "ye", "ㅗ": "o", "ㅘ": "wa",
        "ㅙ": "wae", "ㅚ": "oe", "ㅛ": "yo", "ㅜ": "u", "ㅝ": "wo",
        "ㅞ": "we", "ㅟ": "wi", "ㅠ": "yu", "ㅡ": "eu", "ㅢ": "ui",
        "ㅣ": "i"
    }

    FINAL_MAP = {
        "": "", "ㄱ": "k", "ㄲ": "k", "ㄳ": "k", "ㄴ": "n", "ㄵ": "n",
        "ㄶ": "n", "ㄷ": "t", "ㄹ": "l", "ㄺ": "k", "ㄻ": "m",
        "ㄼ": "l", "ㄽ": "l", "ㄾ": "l", "ㄿ": "p", "ㅀ": "l",
        "ㅁ": "m", "ㅂ": "p", "ㅄ": "p", "ㅅ": "t", "ㅆ": "t",
        "ㅇ": "ng", "ㅈ": "t", "ㅊ": "t", "ㅋ": "k", "ㅌ": "t",
        "ㅍ": "p", "ㅎ": "t"
    }

    result = INITIAL_MAP.get(initial, "") + VOWEL_MAP.get(vowel, "") + FINAL_MAP.get(final, "")
    return result


def romanize_korean(text: str) -> str:
    """Convert Korean text to romanized form"""
    text = normalize_korean(text)
    result = []

    for i, char in enumerate(text):
        if "가" <= char <= "힣":
            next_char = text[i + 1] if i + 1 < len(text) else None
            result.append(romanize_syllable(char, next_char))
        else:
            result.append(char)

    return "".join(result)


def capitalize_first(text: str) -> str:
    """Capitalize first letter of each word"""
    return " ".join(word.capitalize() for word in text.split())


def clean_address(address: str) -> tuple:
    """
    Clean and parse Korean address
    Returns: (base_address, detail_address)
    """
    address = normalize_korean(address.strip())

    # Remove delivery notes (text after certain patterns)
    address = re.split(r"[.!~]", address)[0].strip()

    # Extract detail address (동/호수)
    detail_match = re.search(r"(\d+동\s*\d+호|\d+-\d+|\d+호|\d+동|\d+층)", address)
    detail = detail_match.group(0) if detail_match else ""

    # Remove parenthetical content (동명, 건물명)
    base = re.sub(r"\([^)]*\)", "", address)

    # Remove detail from base
    if detail:
        base = re.sub(re.escape(detail), "", base)

    base = re.sub(r"\s+", " ", base).strip()

    return base, detail


def convert_detail(detail: str) -> str:
    """Convert detail address (동/호) to English format"""
    if not detail:
        return ""

    # 830동 802호 -> 830-802
    match = re.match(r"(\d+)동\s*(\d+)호?", detail)
    if match:
        return f"{match.group(1)}-{match.group(2)}"

    # 1503호 -> 1503
    match = re.match(r"(\d+)호", detail)
    if match:
        return match.group(1)

    # 3층 -> 3F
    match = re.match(r"(\d+)층", detail)
    if match:
        return f"{match.group(1)}F"

    return detail


def convert_korean_address_to_english(korean_addr: str) -> str:
    """
    Convert Korean address to English (romanized) format

    Example:
        경기도 평택시 고덕국제1로 50 (고덕동, 호반써밋 고덕신도시) 830동 802호
        -> 830-802, 50 Godeokgukje 1-ro, Pyeongtaek-si, Gyeonggi-do, Korea
    """
    if not korean_addr or not korean_addr.strip():
        return ""

    korean_addr = normalize_korean(korean_addr)
    base, detail = clean_address(korean_addr)

    parts = base.split()
    result_parts = []

    # Track what we've found
    sido = ""
    sigungu = ""
    road = ""
    number = ""

    for i, part in enumerate(parts):
        # Check for 시/도
        for key, value in MAPPING["시도"].items():
            if key in part:
                sido = value
                break

        # Check for road names
        for suffix, eng_suffix in MAPPING["도로_suffix"].items():
            if suffix in part:
                # Extract road name and number
                road_match = re.match(r"(.+?)(\d+)?(" + suffix + r")(\d*번?길?)?", part)
                if road_match:
                    road_name = road_match.group(1)
                    road_num = road_match.group(2) or ""
                    road_num2 = road_match.group(4) or ""

                    romanized = romanize_korean(road_name)
                    road = capitalize_first(romanized) + road_num + eng_suffix
                    if road_num2:
                        road += road_num2.replace("번길", "-gil").replace("번", "beon-")
                break

        # Check for 시/군/구
        for suffix, eng_suffix in MAPPING["시군구_suffix"].items():
            if part.endswith(suffix) and suffix in ["시", "군", "구"]:
                name = part[:-1]  # Remove suffix
                romanized = romanize_korean(name)
                sigungu = capitalize_first(romanized) + eng_suffix
                break

        # Check for street number
        if re.match(r"^\d+(-\d+)?$", part):
            number = part

    # Build result in Western order
    result_components = []

    detail_eng = convert_detail(detail)
    if detail_eng:
        result_components.append(detail_eng)

    if number:
        result_components.append(number)

    if road:
        result_components.append(road)

    if sigungu:
        result_components.append(sigungu)

    if sido:
        result_components.append(sido)

    result_components.append("Korea")

    return ", ".join(result_components)


def main():
    import sys

    if len(sys.argv) < 2:
        print("Usage: python convert_address.py <korean_address>")
        print("Example: python convert_address.py '서울특별시 강남구 테헤란로 123'")
        sys.exit(1)

    address = " ".join(sys.argv[1:])
    result = convert_korean_address_to_english(address)
    print(result)


if __name__ == "__main__":
    main()
