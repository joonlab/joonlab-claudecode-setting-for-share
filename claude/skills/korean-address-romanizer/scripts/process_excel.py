#!/usr/bin/env python3
"""
Excel Address Processor
엑셀 파일의 한국어 주소 컬럼을 영문으로 변환
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# Import converter from same directory
sys.path.insert(0, str(Path(__file__).parent))
from convert_address import convert_korean_address_to_english


def find_address_column(df: pd.DataFrame) -> str:
    """Find the address column in DataFrame"""
    # Common address column patterns
    patterns = ["주소", "輸出先", "address", "addr", "住所"]

    for col in df.columns:
        col_str = str(col).lower()
        for pattern in patterns:
            if pattern.lower() in col_str:
                return col

    return None


def process_excel(input_path: str, output_path: str = None, address_col: str = None) -> dict:
    """
    Process Excel file and convert Korean addresses to English

    Args:
        input_path: Path to input Excel file
        output_path: Path to output Excel file (default: adds _영문주소 suffix)
        address_col: Name of address column (auto-detected if not provided)

    Returns:
        dict with statistics
    """
    input_path = Path(input_path)

    if output_path is None:
        output_path = input_path.parent / f"{input_path.stem}_영문주소{input_path.suffix}"

    # Read Excel file
    # Try with header at row 1 first (common pattern for this file format)
    df = pd.read_excel(input_path, header=1)

    # Find address column
    if address_col is None:
        address_col = find_address_column(df)
        if address_col is None:
            # Try with header at row 0
            df = pd.read_excel(input_path, header=0)
            address_col = find_address_column(df)

    if address_col is None:
        raise ValueError("Could not find address column. Please specify with --address-col")

    print(f"Found address column: {address_col}")
    print(f"Total rows: {len(df)}")

    # Convert addresses
    success_count = 0
    fail_count = 0

    english_addresses = []

    for idx, addr in enumerate(df[address_col]):
        if pd.isna(addr) or str(addr).strip() == "":
            english_addresses.append("")
            continue

        try:
            english = convert_korean_address_to_english(str(addr))
            english_addresses.append(english)
            success_count += 1
        except Exception as e:
            english_addresses.append(f"ERROR: {str(e)}")
            fail_count += 1

    # Add new column
    new_col_name = "영문주소 (English Address)"
    df[new_col_name] = english_addresses

    # Save to output file
    df.to_excel(output_path, index=False)

    stats = {
        "input_file": str(input_path),
        "output_file": str(output_path),
        "address_column": address_col,
        "total_rows": len(df),
        "success_count": success_count,
        "fail_count": fail_count,
        "empty_count": len(df) - success_count - fail_count
    }

    print(f"\nConversion complete!")
    print(f"Success: {success_count}")
    print(f"Failed: {fail_count}")
    print(f"Empty: {stats['empty_count']}")
    print(f"Output saved to: {output_path}")

    return stats


def main():
    parser = argparse.ArgumentParser(
        description="Convert Korean addresses in Excel file to English (romanized)"
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to input Excel file"
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Path to output Excel file (default: input_영문주소.xlsx)"
    )
    parser.add_argument(
        "--address-col", "-c",
        default=None,
        help="Name of address column (auto-detected if not provided)"
    )

    args = parser.parse_args()

    try:
        stats = process_excel(args.input, args.output, args.address_col)
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
