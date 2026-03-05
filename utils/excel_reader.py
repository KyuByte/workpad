# utils/excel_reader.py
from __future__ import annotations

from pathlib import Path
from typing import Any, List

import pandas as pd


def read_excel_column_values(file_path: Path, column_name: str) -> List[Any]:
    """Read all values from a specific column in an Excel file by header name.

    Args:
        file_path: Path to the Excel file.
        column_name: Excel column header name.

    Returns:
        List of values from the column.

    Raises:
        ValueError: When the column does not exist.
    """
    df = pd.read_excel(file_path)

    if column_name not in df.columns:
        raise ValueError(
            f"Column '{column_name}' not found. "
            f"Available columns: {list(df.columns)}"
        )

    return df[column_name].tolist()


def read_excel_column_by_index(
    file_path: Path,
    col_index: int,
) -> List[Any]:
    """Read all values from a column by its numeric index (0-based).

    Args:
        file_path: Path to the Excel file.
        col_index: Column index (0-based).
            e.g., 0 = A열, 1 = B열, 2 = C열...

    Returns:
        List of values in the given column index.

    Raises:
        IndexError: When the index is out of range.
    """
    df = pd.read_excel(file_path)

    if col_index < 0 or col_index >= len(df.columns):
        raise IndexError(
            f"Column index {col_index} out of range. "
            f"Valid range: 0 ~ {len(df.columns)-1}"
        )

    col_name = df.columns[col_index]
    return df[col_name].tolist()
