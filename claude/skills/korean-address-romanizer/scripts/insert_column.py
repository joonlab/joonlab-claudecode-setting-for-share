#!/usr/bin/env python3
"""
Insert English Address Column into Original Excel File
원본 엑셀 파일에 영문주소 컬럼을 삽입하는 헬퍼 스크립트
"""

import argparse
import json
import sys
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


def find_address_column_index(ws, header_row: int = 2) -> tuple:
    """
    Find the address column index in worksheet

    Returns: (column_index, column_name) or (None, None)
    """
    patterns = ["주소", "輸出先", "address", "addr", "住所"]

    for col_idx in range(1, ws.max_column + 1):
        cell_value = ws.cell(row=header_row, column=col_idx).value
        if cell_value:
            cell_str = str(cell_value).lower()
            for pattern in patterns:
                if pattern.lower() in cell_str:
                    return col_idx, cell_value

    return None, None


def insert_english_address_column(
    file_path: str,
    english_addresses: list,
    header_row: int = 2,
    data_start_row: int = 3
) -> dict:
    """
    Insert English address column next to Korean address column

    Args:
        file_path: Path to Excel file
        english_addresses: List of English addresses (same order as original)
        header_row: Row number of header (1-indexed)
        data_start_row: Row number where data starts (1-indexed)

    Returns:
        dict with statistics
    """
    wb = load_workbook(file_path)
    ws = wb.active

    # Find address column
    addr_col_idx, addr_col_name = find_address_column_index(ws, header_row)
    if addr_col_idx is None:
        raise ValueError("Could not find address column")

    # Insert new column after address column
    new_col_idx = addr_col_idx + 1
    ws.insert_cols(new_col_idx)

    # Set header
    ws.cell(row=header_row, column=new_col_idx, value="영문주소 (English Address)")

    # Fill in English addresses
    for i, eng_addr in enumerate(english_addresses):
        row_idx = data_start_row + i
        ws.cell(row=row_idx, column=new_col_idx, value=eng_addr)

    # Save to original file
    wb.save(file_path)

    return {
        "file_path": file_path,
        "address_column": addr_col_name,
        "new_column_index": new_col_idx,
        "rows_processed": len(english_addresses)
    }


def main():
    parser = argparse.ArgumentParser(
        description="Insert English address column into Excel file"
    )
    parser.add_argument(
        "--file", "-f",
        required=True,
        help="Path to Excel file"
    )
    parser.add_argument(
        "--addresses", "-a",
        required=True,
        help="JSON file containing list of English addresses"
    )
    parser.add_argument(
        "--header-row",
        type=int,
        default=2,
        help="Header row number (1-indexed, default: 2)"
    )
    parser.add_argument(
        "--data-start-row",
        type=int,
        default=3,
        help="Data start row number (1-indexed, default: 3)"
    )

    args = parser.parse_args()

    # Load English addresses from JSON
    with open(args.addresses, "r", encoding="utf-8") as f:
        english_addresses = json.load(f)

    try:
        stats = insert_english_address_column(
            args.file,
            english_addresses,
            args.header_row,
            args.data_start_row
        )
        print(f"Success! Processed {stats['rows_processed']} rows")
        print(f"New column inserted after: {stats['address_column']}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
