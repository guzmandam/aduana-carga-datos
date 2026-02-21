from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd


@dataclass(slots=True)
class ErrorHandlingConfig:
    mode: str = "strict"
    stop_on_structural_error: bool = True
    stop_on_referential_error: bool = True
    stop_on_business_error: bool = True


@dataclass(slots=True)
class OutputConfig:
    report_format: str = "both"
    report_dir: str = "reports"
    log_dir: str = "logs"


@dataclass(slots=True)
class ParsingConfig:
    expected_root_file_id: str = "501"


@dataclass(slots=True)
class LoadConfigModel:
    enabled: bool = False
    mode: str = "upsert"
    batch_size: int = 1000
    dry_run: bool = False
    schema: str = "public"


@dataclass(slots=True)
class PipelineConfig:
    error_handling: ErrorHandlingConfig = field(default_factory=ErrorHandlingConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    parsing: ParsingConfig = field(default_factory=ParsingConfig)
    load: LoadConfigModel = field(default_factory=LoadConfigModel)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PipelineConfig":
        return cls(
            error_handling=ErrorHandlingConfig(**data.get("error_handling", {})),
            output=OutputConfig(**data.get("output", {})),
            parsing=ParsingConfig(**data.get("parsing", {})),
            load=LoadConfigModel(**data.get("load", {})),
        )


@dataclass(slots=True)
class PipelineMetrics:
    duration_seconds: float = 0.0
    files_processed: int = 0
    rows_processed_by_file: Dict[str, int] = field(default_factory=dict)
    structural_issue_count: int = 0
    referential_error_count: int = 0
    referential_warning_count: int = 0
    business_error_count: int = 0
    business_warning_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class PipelineResult:
    success: bool
    mode: str
    data_dict: Dict[str, pd.DataFrame]
    structural_issues: Dict[str, Any]
    referential_report: Optional[Dict[str, Any]]
    business_reports_by_file: Dict[str, Dict[str, Any]]
    metrics: PipelineMetrics
    consolidated_report_paths: Dict[str, str] = field(default_factory=dict)
    log_path: Optional[str] = None
    load_result: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "mode": self.mode,
            "data_files": sorted(self.data_dict.keys(), key=int) if self.data_dict else [],
            "structural_issues": self.structural_issues,
            "referential_report": self.referential_report,
            "business_reports_by_file": self.business_reports_by_file,
            "metrics": self.metrics.to_dict(),
            "consolidated_report_paths": self.consolidated_report_paths,
            "log_path": self.log_path,
            "load_result": self.load_result,
        }
