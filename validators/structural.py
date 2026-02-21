from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Iterable, List, Tuple

import pandas as pd

from exceptions import StructuralValidationError


def validate_columns(file_id: str, actual_headers: List[str], expected_headers: List[str]) -> None:
    if actual_headers == expected_headers:
        return

    missing = [header for header in expected_headers if header not in actual_headers]
    extra = [header for header in actual_headers if header not in expected_headers]
    order_mismatch = sorted(actual_headers) == sorted(expected_headers) and actual_headers != expected_headers

    details: List[str] = []
    if missing:
        details.append(f"missing={missing}")
    if extra:
        details.append(f"extra={extra}")
    if order_mismatch:
        details.append("column order mismatch")

    details_msg = ", ".join(details) if details else "unknown mismatch"
    raise StructuralValidationError(f"[{file_id}] header validation failed: {details_msg}")


def validate_types(file_id: str, df: pd.DataFrame, table_schema: Dict[str, Any]) -> pd.DataFrame:
    cast_df = df.copy()
    for column_schema in table_schema["columns"]:
        column_name = column_schema["name"]
        column_type = column_schema["type"]
        if column_name not in cast_df.columns:
            continue

        casted_values = []
        for idx, value in cast_df[column_name].items():
            if value is None:
                casted_values.append(None)
                continue
            if isinstance(value, str) and value == "":
                casted_values.append(value)
                continue

            line_number = _line_number_for(cast_df, idx)
            try:
                casted_values.append(_cast_value(value=value, column_type=column_type))
            except (ValueError, InvalidOperation) as exc:
                raise StructuralValidationError(
                    f"[{file_id}] invalid value at line={line_number}, column={column_name}, "
                    f"value={value!r}, expected_type={column_type}"
                ) from exc

        cast_df[column_name] = casted_values
    return cast_df


def validate_nullable(file_id: str, df: pd.DataFrame, table_schema: Dict[str, Any]) -> None:
    for column_schema in table_schema["columns"]:
        column_name = column_schema["name"]
        if column_schema["nullable"]:
            continue
        if column_name not in df.columns:
            continue

        for idx, value in df[column_name].items():
            if value is None:
                line_number = _line_number_for(df, idx)
                raise StructuralValidationError(
                    f"[{file_id}] nullability violation at line={line_number}, column={column_name}"
                )


def _cast_value(*, value: Any, column_type: str) -> Any:
    if column_type == "str":
        return value if isinstance(value, str) else str(value)
    if column_type == "int":
        if isinstance(value, int):
            return value
        return int(str(value))
    if column_type == "decimal":
        return Decimal(str(value))
    if column_type == "date":
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    if column_type == "datetime":
        return datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
    raise ValueError(f"Unsupported type {column_type}")


def _line_number_for(df: pd.DataFrame, idx: Any) -> int:
    if "__line_number__" in df.columns:
        return int(df.loc[idx, "__line_number__"])
    # Data starts after header, so +2 maps zero-based row index to line number.
    return int(idx) + 2
