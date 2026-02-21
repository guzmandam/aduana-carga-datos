from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from .registry_models import RegistrySchema

EXPECTED_FILE_IDS = {
    "501",
    "502",
    "503",
    "504",
    "505",
    "506",
    "507",
    "508",
    "509",
    "510",
    "511",
    "512",
    "520",
    "551",
    "552",
    "553",
    "554",
    "555",
    "556",
    "557",
    "558",
    "701",
    "702",
}

DEFAULT_REGISTRY_PATH = Path(__file__).with_name("registry.json")


def load_registry(path: Optional[Path] = None, validate: bool = True) -> Dict[str, Any]:
    registry_path = path or DEFAULT_REGISTRY_PATH
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    if validate:
        validate_registry_contract(data)
    return data


def load_registry_model(path: Optional[Path] = None) -> RegistrySchema:
    return RegistrySchema.model_validate(load_registry(path=path, validate=True))


def get_table_schema(file_id: str, registry: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    data = dict(registry) if registry is not None else load_registry()
    try:
        return data["tables"][file_id]
    except KeyError as exc:
        raise KeyError(f"Unknown file_id in registry: {file_id}") from exc


def get_expected_headers(file_id: str, registry: Optional[Mapping[str, Any]] = None) -> List[str]:
    table_schema = get_table_schema(file_id=file_id, registry=registry)
    return [column["name"] for column in table_schema["columns"]]


def get_fk_graph(registry: Optional[Mapping[str, Any]] = None) -> Dict[str, List[str]]:
    data = dict(registry) if registry is not None else load_registry()
    graph: Dict[str, List[str]] = {}
    for child_id, table in data["tables"].items():
        parents: List[str] = []
        for fk in table.get("foreign_keys", []):
            parent_id = fk["references"]["table"]
            if parent_id not in parents:
                parents.append(parent_id)
        graph[child_id] = parents
    return graph


def get_catalog(catalog_name: str, registry: Optional[Mapping[str, Any]] = None) -> List[str]:
    data = dict(registry) if registry is not None else load_registry()
    catalogs = data.get("catalogs", {})
    if catalog_name not in catalogs:
        raise KeyError(f"Unknown catalog in registry: {catalog_name}")
    values = catalogs[catalog_name].get("observed_values", [])
    return list(values)


def validate_registry_contract(registry: Mapping[str, Any]) -> None:
    RegistrySchema.model_validate(registry)

    tables = registry["tables"]
    table_ids = set(tables.keys())
    if table_ids != EXPECTED_FILE_IDS:
        missing = sorted(EXPECTED_FILE_IDS - table_ids)
        extra = sorted(table_ids - EXPECTED_FILE_IDS)
        raise ValueError(f"Invalid table IDs in registry. missing={missing}, extra={extra}")

    for file_id, table in tables.items():
        columns = table["columns"]
        column_names = [col["name"] for col in columns]
        if len(column_names) != len(set(column_names)):
            raise ValueError(f"Duplicate column names detected in table {file_id}")
        if len(columns) != table["declared_column_count"]:
            raise ValueError(
                f"declared_column_count mismatch in {file_id}: "
                f"{table['declared_column_count']} != {len(columns)}"
            )

        unknown_pk_columns = [name for name in table["primary_key"] if name not in column_names]
        if unknown_pk_columns:
            raise ValueError(f"Table {file_id} has PK columns not present in columns: {unknown_pk_columns}")

        parent = table.get("parent")
        if parent is not None and parent not in tables:
            raise ValueError(f"Table {file_id} references unknown parent {parent}")

        for fk in table.get("foreign_keys", []):
            parent_table = fk["references"]["table"]
            if parent_table not in tables:
                raise ValueError(f"Table {file_id} has FK to unknown table {parent_table}")
            parent_columns = {col["name"] for col in tables[parent_table]["columns"]}
            for mapping in fk["column_mapping"]:
                child_column = mapping["child_column"]
                parent_column = mapping["parent_column"]
                if child_column not in column_names:
                    raise ValueError(f"Table {file_id} has FK child column not found: {child_column}")
                if parent_column not in parent_columns:
                    raise ValueError(
                        f"Table {file_id} has FK parent column {parent_column} "
                        f"not found in table {parent_table}"
                    )

    # Contract checks for known irregular headers from SSoT
    irregular_expectations = {
        "506": "FechaValidacionPagoR",
        "507": "FechaValidacionPagoR",
        "511": "FechaValidacionPagoR",
    }
    for file_id, expected_last_col in irregular_expectations.items():
        last_col = tables[file_id]["columns"][-1]["name"]
        if last_col != expected_last_col:
            raise ValueError(
                f"Table {file_id} last column must be {expected_last_col}, got {last_col}"
            )
    if "MunicpioDestinatario" not in [col["name"] for col in tables["520"]["columns"]]:
        raise ValueError("Table 520 must preserve ASC header MunicpioDestinatario")

    empty_allowed_expected = {"508", "512", "552", "555"}
    empty_allowed_seen = {fid for fid, table in tables.items() if table["allows_empty"]}
    if not empty_allowed_expected.issubset(empty_allowed_seen):
        raise ValueError(
            "Registry must mark empty-allowed tables from SSoT: "
            f"expected subset {sorted(empty_allowed_expected)}, got {sorted(empty_allowed_seen)}"
        )
