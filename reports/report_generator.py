from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def build_consolidated_report_payload(
    *,
    mode: str,
    success: bool,
    files_processed: list[str],
    structural_issues: Dict[str, Any],
    referential_report: Dict[str, Any] | None,
    business_reports_by_file: Dict[str, Dict[str, Any]],
    metrics: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "summary": {
            "success": success,
            "mode": mode,
            "files_processed": files_processed,
            "duration_seconds": metrics.get("duration_seconds", 0.0),
            "structural_issue_count": metrics.get("structural_issue_count", 0),
            "referential_error_count": metrics.get("referential_error_count", 0),
            "business_error_count": metrics.get("business_error_count", 0),
            "business_warning_count": metrics.get("business_warning_count", 0),
        },
        "metrics": metrics,
        "structural_issues": structural_issues,
        "referential_report": referential_report,
        "business_reports_by_file": business_reports_by_file,
    }


def write_consolidated_report_json(payload: Dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return output_path


def write_consolidated_report_html(payload: Dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary = payload["summary"]
    structural_issues = payload.get("structural_issues", {})
    referential_report = payload.get("referential_report") or {}
    business_reports = payload.get("business_reports_by_file", {})

    rows = []
    for file_id, report in business_reports.items():
        rows.append(
            "<tr>"
            f"<td>{file_id}</td>"
            f"<td>{report.get('error_count', 0)}</td>"
            f"<td>{report.get('warning_count', 0)}</td>"
            f"<td>{report.get('total_violations', 0)}</td>"
            "</tr>"
        )

    html = (
        "<html><head><meta charset='utf-8'><title>Consolidated Validation Report</title></head><body>"
        "<h1>Consolidated Validation Report</h1>"
        f"<p>Success: {summary['success']}</p>"
        f"<p>Mode: {summary['mode']}</p>"
        f"<p>Files processed: {len(summary['files_processed'])}</p>"
        f"<p>Duration (s): {summary['duration_seconds']}</p>"
        "<h2>Summary counts</h2>"
        f"<pre>{summary}</pre>"
        "<h2>Structural issues</h2>"
        f"<pre>{structural_issues}</pre>"
        "<h2>Referential report</h2>"
        f"<pre>{referential_report}</pre>"
        "<h2>Business reports by file</h2>"
        "<table border='1' cellspacing='0' cellpadding='6'>"
        "<thead><tr><th>File</th><th>Errors</th><th>Warnings</th><th>Total</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        "</body></html>"
    )
    output_path.write_text(html, encoding="utf-8")
    return output_path
