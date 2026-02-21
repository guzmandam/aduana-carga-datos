from __future__ import annotations

import json
from pathlib import Path

from validators.models import ValidationReport


def write_referential_report_json(report: ValidationReport, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report.to_dict(), ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return output_path


def write_referential_report_html(report: ValidationReport, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for violation in report.violations:
        rows.append(
            "<tr>"
            f"<td>{violation.child_table}</td>"
            f"<td>{violation.parent_table}</td>"
            f"<td>{violation.reason}</td>"
            f"<td>{violation.row_line if violation.row_line is not None else ''}</td>"
            f"<td>{violation.fk_values}</td>"
            f"<td>{violation.message}</td>"
            "</tr>"
        )

    html = (
        "<html><head><meta charset='utf-8'><title>Referential Validation Report</title></head><body>"
        "<h1>Referential Validation Report</h1>"
        f"<p>Total violations: {report.total_violations}</p>"
        "<h2>Violations by table</h2>"
        f"<pre>{report.violations_by_table}</pre>"
        "<h2>Violations</h2>"
        "<table border='1' cellspacing='0' cellpadding='6'>"
        "<thead><tr>"
        "<th>Child table</th><th>Parent table</th><th>Reason</th>"
        "<th>Row line</th><th>FK values</th><th>Message</th>"
        "</tr></thead><tbody>"
        f"{''.join(rows)}"
        "</tbody></table></body></html>"
    )
    output_path.write_text(html, encoding="utf-8")
    return output_path
