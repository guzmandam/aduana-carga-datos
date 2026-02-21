from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple

import pandas as pd

from db.schemas import load_registry
from exceptions import ReferentialIntegrityError
from .models import ReferentialViolation, ValidationReport


def validate_foreign_keys(
    data_dict: Mapping[str, pd.DataFrame],
    *,
    strict: bool = True,
    registry: Optional[Mapping[str, Any]] = None,
) -> ValidationReport:
    registry_data: Mapping[str, Any] = registry or load_registry()
    tables: Mapping[str, Any] = registry_data["tables"]
    report = ValidationReport()

    for child_table_id in sorted(tables.keys(), key=int):
        child_schema = tables[child_table_id]
        foreign_keys = child_schema.get("foreign_keys", [])
        if not foreign_keys:
            continue
        if child_table_id not in data_dict:
            continue

        child_df = data_dict[child_table_id]
        for fk_spec in foreign_keys:
            parent_table_id = fk_spec["references"]["table"]
            if parent_table_id not in data_dict:
                report.violations.append(
                    ReferentialViolation(
                        child_table=child_table_id,
                        parent_table=parent_table_id,
                        reason="missing_parent_table",
                        message=(
                            f"Parent table {parent_table_id} required by child {child_table_id} "
                            "is missing in input data"
                        ),
                    )
                )
                continue

            parent_df = data_dict[parent_table_id]
            column_mapping = fk_spec["column_mapping"]
            child_columns = [item["child_column"] for item in column_mapping]
            parent_columns = [item["parent_column"] for item in column_mapping]

            if not _has_columns(child_df, child_columns):
                report.violations.append(
                    ReferentialViolation(
                        child_table=child_table_id,
                        parent_table=parent_table_id,
                        reason="missing_child_columns",
                        message=(
                            f"Child table {child_table_id} lacks required columns for FK mapping: "
                            f"{child_columns}"
                        ),
                    )
                )
                continue
            if not _has_columns(parent_df, parent_columns):
                report.violations.append(
                    ReferentialViolation(
                        child_table=child_table_id,
                        parent_table=parent_table_id,
                        reason="missing_parent_columns",
                        message=(
                            f"Parent table {parent_table_id} lacks required columns for FK mapping: "
                            f"{parent_columns}"
                        ),
                    )
                )
                continue

            parent_keys = _build_key_set(parent_df, parent_columns)
            for row_index, row in child_df.iterrows():
                child_key = _row_key(row=row, columns=child_columns)
                fk_values = {col: row[col] for col in child_columns}
                row_line = _infer_row_line(row_index)

                if _has_null_component(child_key):
                    report.violations.append(
                        ReferentialViolation(
                            child_table=child_table_id,
                            parent_table=parent_table_id,
                            reason="fk_null_component",
                            row_index=int(row_index),
                            row_line=row_line,
                            fk_values=fk_values,
                            message=(
                                f"Child table {child_table_id} has null/empty FK component "
                                f"for parent {parent_table_id}"
                            ),
                        )
                    )
                    continue

                if child_key not in parent_keys:
                    report.violations.append(
                        ReferentialViolation(
                            child_table=child_table_id,
                            parent_table=parent_table_id,
                            reason="orphan_fk",
                            row_index=int(row_index),
                            row_line=row_line,
                            fk_values=fk_values,
                            message=(
                                f"Orphan FK in child {child_table_id} referencing {parent_table_id}: "
                                f"{fk_values}"
                            ),
                        )
                    )

    if strict and report.has_violations:
        raise ReferentialIntegrityError(
            f"Referential validation failed with {report.total_violations} violations",
            report=report,
        )

    return report


def _build_key_set(df: pd.DataFrame, columns: Sequence[str]) -> set[Tuple[Any, ...]]:
    keys: set[Tuple[Any, ...]] = set()
    for _, row in df.iterrows():
        keys.add(_row_key(row=row, columns=columns))
    return keys


def _row_key(*, row: pd.Series, columns: Sequence[str]) -> Tuple[Any, ...]:
    values = []
    for column in columns:
        values.append(_normalize_key_component(row[column]))
    return tuple(values)


def _normalize_key_component(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value


def _has_null_component(key: Iterable[Any]) -> bool:
    for value in key:
        if value is None:
            return True
        if isinstance(value, str) and value == "":
            return True
    return False


def _has_columns(df: pd.DataFrame, expected_columns: Sequence[str]) -> bool:
    columns = set(df.columns)
    return all(column in columns for column in expected_columns)


def _infer_row_line(row_index: Any) -> int:
    try:
        return int(row_index) + 2
    except (TypeError, ValueError):
        return -1
