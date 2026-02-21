from __future__ import annotations

import json
from pathlib import Path

from validators.models import ValidationReport


def write_business_report_json(report: ValidationReport, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report.to_dict(), ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return output_path


def write_business_report_html(report: ValidationReport, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for violation in report.violations:
        rows.append(
            "<tr>"
            f"<td>{getattr(violation, 'file_id', getattr(violation, 'child_table', ''))}</td>"
            f"<td>{getattr(violation, 'rule_name', getattr(violation, 'reason', ''))}</td>"
            f"<td>{getattr(violation, 'severity', 'error')}</td>"
            f"<td>{getattr(violation, 'row_line', '')}</td>"
            f"<td>{getattr(violation, 'column', '')}</td>"
            f"<td>{getattr(violation, 'value', '')}</td>"
            f"<td>{violation.message}</td>"
            "</tr>"
        )

    html = (
        "<html><head><meta charset='utf-8'><title>Business Validation Report</title></head><body>"
        "<h1>Business Validation Report</h1>"
        f"<p>Total violations: {report.total_violations}</p>"
        f"<p>Errors: {report.error_count} | Warnings: {report.warning_count}</p>"
        "<h2>Violations by table</h2>"
        f"<pre>{report.violations_by_table}</pre>"
        "<h2>Violations</h2>"
        "<table border='1' cellspacing='0' cellpadding='6'>"
        "<thead><tr>"
        "<th>Table</th><th>Rule</th><th>Severity</th><th>Line</th>"
        "<th>Column</th><th>Value</th><th>Message</th>"
        "</tr></thead><tbody>"
        f"{''.join(rows)}"
        "</tbody></table></body></html>"
    )
    output_path.write_text(html, encoding="utf-8")
    return output_path
