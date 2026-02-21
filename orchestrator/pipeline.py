from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, Tuple

import yaml

from db.schemas import load_registry
from exceptions import BusinessValidationError, ReferentialIntegrityError, StructuralValidationError
from loaders.models import LoadConfig
from loaders.supabase_loader import load_to_supabase
from orchestrator.models import PipelineConfig, PipelineMetrics, PipelineResult
from parsers.asc_parser import parse_asc_file
from reports.report_generator import (
    build_consolidated_report_payload,
    write_consolidated_report_html,
    write_consolidated_report_json,
)
from validators.business import load_rules_config, validate_business_rules
from validators.referential import validate_foreign_keys


def load_pipeline_config(path: Path = Path("config/pipeline_config.yaml")) -> PipelineConfig:
    if not path.exists():
        return PipelineConfig()
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return PipelineConfig()
    return PipelineConfig.from_dict(raw)


def run_pipeline(
    input_dir: Path,
    config: PipelineConfig,
    output_dir: Path | None = None,
    *,
    business_rules_path: Path | None = Path("config/validation_rules.yaml"),
    load_to_db: bool | None = None,
    load_mode: str | None = None,
    batch_size: int | None = None,
    dry_run_load: bool | None = None,
) -> PipelineResult:
    start = perf_counter()
    report_dir = output_dir or Path(config.output.report_dir)
    log_path = _configure_logging(Path(config.output.log_dir))
    logger = logging.getLogger("pipeline")
    logger.info("Starting pipeline for input directory: %s", input_dir)

    data_dict: Dict[str, Any] = {}
    structural_issues: Dict[str, Any] = {}
    business_reports_by_file: Dict[str, Dict[str, Any]] = {}
    referential_report_data: Dict[str, Any] | None = None
    load_result_data: Dict[str, Any] | None = None
    metrics = PipelineMetrics()

    asc_files = sorted(input_dir.glob("*.asc"), key=lambda p: p.name)
    if not asc_files:
        raise FileNotFoundError(f"No ASC files found in {input_dir}")

    root_file = config.parsing.expected_root_file_id
    if f"{root_file}.asc" not in {file.name for file in asc_files}:
        msg = f"Required root file {root_file}.asc not found in {input_dir}"
        if config.error_handling.stop_on_structural_error:
            raise StructuralValidationError(msg)
        structural_issues[root_file] = [{"kind": "missing_root_file", "message": msg}]

    parse_mode = "strict" if config.error_handling.mode == "strict" else "permissive"
    for filepath in asc_files:
        file_id = filepath.stem
        try:
            if parse_mode == "strict":
                df = parse_asc_file(file_id=file_id, filepath=filepath, mode="strict")
                issues = []
            else:
                df, issues = parse_asc_file(file_id=file_id, filepath=filepath, mode="permissive")
            data_dict[file_id] = df
            if issues:
                structural_issues[file_id] = issues
        except StructuralValidationError as exc:
            issue = {"kind": "structural_exception", "message": str(exc), "file_id": file_id}
            structural_issues.setdefault(file_id, []).append(issue)
            logger.exception("Structural validation failed for %s", file_id)
            if config.error_handling.stop_on_structural_error:
                raise
            df, issues = parse_asc_file(file_id=file_id, filepath=filepath, mode="permissive")
            data_dict[file_id] = df
            if issues:
                structural_issues[file_id].extend(issues)

    if business_rules_path is not None:
        rules_config = load_rules_config(path=business_rules_path)
        business_strict = config.error_handling.mode == "strict" and config.error_handling.stop_on_business_error
        for file_id in sorted(data_dict.keys(), key=int):
            df = data_dict[file_id]
            try:
                business_report = validate_business_rules(
                    file_id=file_id,
                    df=df,
                    rules_config=rules_config,
                    strict=business_strict,
                )
                business_reports_by_file[file_id] = business_report.to_dict()
            except BusinessValidationError as exc:
                logger.exception("Business validation failed for %s", file_id)
                if exc.report is not None:
                    business_reports_by_file[file_id] = exc.report.to_dict()
                else:
                    business_reports_by_file[file_id] = {
                        "phase": "business",
                        "total_violations": 1,
                        "error_count": 1,
                        "warning_count": 0,
                        "violations_by_table": {file_id: 1},
                        "violations": [{"file_id": file_id, "message": str(exc)}],
                    }
                if config.error_handling.stop_on_business_error:
                    raise
    else:
        logger.info("Business rules validation skipped (--no-business-rules)")

    referential_strict = config.error_handling.mode == "strict" and config.error_handling.stop_on_referential_error
    try:
        referential_report = validate_foreign_keys(data_dict, strict=referential_strict)
        referential_report_data = referential_report.to_dict()
    except ReferentialIntegrityError as exc:
        logger.exception("Referential validation failed")
        referential_report_data = exc.report.to_dict() if exc.report is not None else None
        if config.error_handling.stop_on_referential_error:
            raise

    metrics.duration_seconds = round(perf_counter() - start, 4)
    metrics.files_processed = len(data_dict)
    metrics.rows_processed_by_file = {
        file_id: int(len(df)) for file_id, df in sorted(data_dict.items(), key=lambda kv: int(kv[0]))
    }
    metrics.structural_issue_count = sum(len(items) for items in structural_issues.values())
    if referential_report_data:
        metrics.referential_error_count = int(referential_report_data.get("error_count", 0))
        metrics.referential_warning_count = int(referential_report_data.get("warning_count", 0))
    metrics.business_error_count = int(
        sum(report.get("error_count", 0) for report in business_reports_by_file.values())
    )
    metrics.business_warning_count = int(
        sum(report.get("warning_count", 0) for report in business_reports_by_file.values())
    )

    # Optional load stage (Fase 6)
    should_load = config.load.enabled if load_to_db is None else load_to_db
    if should_load:
        env_load_config = LoadConfig.from_env()
        effective_load_config = LoadConfig(
            mode=load_mode or config.load.mode or env_load_config.mode,
            batch_size=batch_size or config.load.batch_size or env_load_config.batch_size,
            dry_run=(dry_run_load if dry_run_load is not None else config.load.dry_run) or env_load_config.dry_run,
            schema=config.load.schema or env_load_config.schema,
            timeout_seconds=env_load_config.timeout_seconds,
        )
        registry = load_registry()
        load_result = load_to_supabase(data_dict, registry, effective_load_config)
        load_result_data = load_result.to_dict()
        if not load_result.success:
            logger.error("Supabase load finished with errors")

    success = (
        metrics.structural_issue_count == 0
        and metrics.referential_error_count == 0
        and metrics.business_error_count == 0
        and (load_result_data is None or bool(load_result_data.get("success", False)))
    )
    payload = build_consolidated_report_payload(
        mode=config.error_handling.mode,
        success=success,
        files_processed=sorted(data_dict.keys(), key=int),
        structural_issues=structural_issues,
        referential_report=referential_report_data,
        business_reports_by_file=business_reports_by_file,
        metrics=metrics.to_dict(),
    )
    if load_result_data is not None:
        payload["load_result"] = load_result_data

    consolidated_paths: Dict[str, str] = {}
    if config.output.report_format in {"json", "both"}:
        json_path = report_dir / "validation_report_consolidated.json"
        write_consolidated_report_json(payload, json_path)
        consolidated_paths["json"] = str(json_path)
    if config.output.report_format in {"html", "both"}:
        html_path = report_dir / "validation_report_consolidated.html"
        write_consolidated_report_html(payload, html_path)
        consolidated_paths["html"] = str(html_path)

    logger.info("Pipeline completed. success=%s", success)
    return PipelineResult(
        success=success,
        mode=config.error_handling.mode,
        data_dict=data_dict,
        structural_issues=structural_issues,
        referential_report=referential_report_data,
        business_reports_by_file=business_reports_by_file,
        metrics=metrics,
        consolidated_report_paths=consolidated_paths,
        log_path=str(log_path),
        load_result=load_result_data,
    )


def _configure_logging(log_dir: Path) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
    return log_path
