from __future__ import annotations


def file_id_to_table_name(file_id: str) -> str:
    return f"asc_{file_id}"
