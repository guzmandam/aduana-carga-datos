from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


def clean_whitespace(df: pd.DataFrame) -> pd.DataFrame:
    for column in df.columns:
        if column == "__line_number__":
            continue
        df[column] = df[column].map(lambda value: value.strip() if isinstance(value, str) else value)
    return df


def normalize_empty_values(
    df: pd.DataFrame,
    *,
    file_id: str,
    table_schema: Dict[str, Any],
    global_rules: Dict[str, Any],
) -> pd.DataFrame:
    nullable_map = {column["name"]: column["nullable"] for column in table_schema["columns"]}
    global_tokens = set(global_rules["null_normalization"]["global_tokens"])
    file_overrides = global_rules["null_normalization"]["column_overrides"].get(file_id, {})

    for column in df.columns:
        if column == "__line_number__":
            continue
        nullable = nullable_map.get(column, False)
        override_tokens = set(file_overrides.get(column, []))
        null_tokens = set(global_tokens) | override_tokens

        if nullable:
            df[column] = df[column].map(lambda value: None if isinstance(value, str) and value in null_tokens else value)
        elif override_tokens:
            # Registry may define file-specific null markers for non-required legacy fields.
            df[column] = df[column].map(lambda value: None if isinstance(value, str) and value in override_tokens else value)

    return df


def normalize_case(df: pd.DataFrame, *, table_schema: Dict[str, Any]) -> pd.DataFrame:
    excluded_fragments = (
        "Nombre",
        "Descripcion",
        "Observaciones",
        "Calle",
        "Marca",
        "Modelo",
        "NumeroFactura",
        "ProveedorMercancia",
    )
    pk_columns = set(table_schema["primary_key"])
    key_like_prefixes = ("Clave", "Pais", "Rfc", "Curp", "TipoOperacion", "TipoPedimento")

    uppercase_columns: List[str] = []
    for column in table_schema["columns"]:
        column_name = column["name"]
        if any(fragment in column_name for fragment in excluded_fragments):
            continue
        if column_name in pk_columns or column_name.startswith(key_like_prefixes):
            uppercase_columns.append(column_name)

    for column_name in uppercase_columns:
        if column_name not in df.columns:
            continue
        df[column_name] = df[column_name].map(
            lambda value: value.upper() if isinstance(value, str) else value
        )

    return df
