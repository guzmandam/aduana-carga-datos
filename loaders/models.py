from __future__ import annotations

from dataclasses import asdict, dataclass, field
import os
from typing import Any, Dict, List, Optional


@dataclass(slots=True)
class LoadConfig:
    mode: str = "upsert"
    batch_size: int = 1000
    dry_run: bool = False
    schema: str = "public"
    timeout_seconds: Optional[int] = None

    def validate(self) -> None:
        if self.mode not in {"insert", "upsert"}:
            raise ValueError("LoadConfig.mode must be 'insert' or 'upsert'")
        if self.batch_size <= 0:
            raise ValueError("LoadConfig.batch_size must be > 0")

    @classmethod
    def from_env(cls) -> "LoadConfig":
        mode = os.getenv("SUPABASE_LOAD_MODE", "upsert")
        batch_size = int(os.getenv("SUPABASE_BATCH_SIZE", "1000"))
        dry_run = os.getenv("SUPABASE_DRY_RUN", "false").lower() == "true"
        schema = os.getenv("SUPABASE_SCHEMA", "public")
        timeout_raw = os.getenv("SUPABASE_TIMEOUT_SECONDS")
        timeout_seconds = int(timeout_raw) if timeout_raw else None
        return cls(
            mode=mode,
            batch_size=batch_size,
            dry_run=dry_run,
            schema=schema,
            timeout_seconds=timeout_seconds,
        )


@dataclass(slots=True)
class TableLoadResult:
    file_id: str
    table_name: str
    rows_total: int = 0
    rows_loaded: int = 0
    batches: int = 0
    status: str = "pending"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class LoadResult:
    success: bool
    mode: str
    dry_run: bool
    table_results: List[TableLoadResult] = field(default_factory=list)
    load_order: List[str] = field(default_factory=list)
    total_rows_loaded: int = 0
    total_batches: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "mode": self.mode,
            "dry_run": self.dry_run,
            "load_order": self.load_order,
            "total_rows_loaded": self.total_rows_loaded,
            "total_batches": self.total_batches,
            "table_results": [table.to_dict() for table in self.table_results],
        }
