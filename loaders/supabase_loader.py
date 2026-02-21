from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Mapping

import pandas as pd

from db.schemas import get_fk_graph
from db.supabase_conn import get_supabase_client
from loaders.models import LoadConfig, LoadResult, TableLoadResult
from loaders.table_mapper import file_id_to_table_name


def load_to_supabase(
    data_dict: Mapping[str, pd.DataFrame],
    registry: Mapping[str, Any],
    load_config: LoadConfig,
) -> LoadResult:
    load_config.validate()
    load_order = _build_load_order(data_dict=data_dict, registry=registry)
    table_results: List[TableLoadResult] = []
    client = None if load_config.dry_run else get_supabase_client(require_service_role=True)

    for file_id in load_order:
        df = data_dict[file_id]
        table_name = file_id_to_table_name(file_id)
        result = TableLoadResult(
            file_id=file_id,
            table_name=table_name,
            rows_total=int(len(df)),
        )
        try:
            if df.empty:
                result.status = "skipped_empty"
                table_results.append(result)
                continue

            records = _df_to_records(df)
            pk = registry["tables"][file_id]["primary_key"]
            batches = _chunk_records(records, load_config.batch_size)
            result.batches = len(batches)

            if load_config.dry_run:
                result.rows_loaded = len(records)
                result.status = "dry_run"
                table_results.append(result)
                continue

            for batch in batches:
                table_api = client.table(table_name)
                if load_config.mode == "insert":
                    table_api.insert(batch).execute()
                else:
                    conflict_cols = ",".join(pk)
                    table_api.upsert(batch, on_conflict=conflict_cols).execute()

            result.rows_loaded = len(records)
            result.status = "loaded"
        except Exception as exc:  # noqa: BLE001
            result.status = "error"
            result.error = str(exc)
        table_results.append(result)

    success = all(result.status in {"loaded", "skipped_empty", "dry_run"} for result in table_results)
    return LoadResult(
        success=success,
        mode=load_config.mode,
        dry_run=load_config.dry_run,
        table_results=table_results,
        load_order=load_order,
        total_rows_loaded=sum(result.rows_loaded for result in table_results),
        total_batches=sum(result.batches for result in table_results),
    )


def _build_load_order(data_dict: Mapping[str, pd.DataFrame], registry: Mapping[str, Any]) -> List[str]:
    graph = get_fk_graph(registry=registry)  # child -> [parent]
    file_ids = sorted(data_dict.keys(), key=int)

    indegree: Dict[str, int] = {file_id: 0 for file_id in file_ids}
    edges: Dict[str, List[str]] = {file_id: [] for file_id in file_ids}
    for child, parents in graph.items():
        if child not in indegree:
            continue
        for parent in parents:
            if parent not in indegree:
                continue
            edges[parent].append(child)
            indegree[child] += 1

    queue = sorted([f for f, d in indegree.items() if d == 0], key=int)
    ordered: List[str] = []
    while queue:
        current = queue.pop(0)
        ordered.append(current)
        for nxt in sorted(edges[current], key=int):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
        queue = sorted(set(queue), key=int)

    if len(ordered) != len(file_ids):
        missing = [f for f in file_ids if f not in ordered]
        ordered.extend(sorted(missing, key=int))
    return ordered


def _df_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        out: Dict[str, Any] = {}
        for column, value in row.items():
            out[column] = _serialize_value(value)
        records.append(out)
    return records


def _serialize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    return value


def _chunk_records(records: List[Dict[str, Any]], size: int) -> List[List[Dict[str, Any]]]:
    return [records[index : index + size] for index in range(0, len(records), size)]
