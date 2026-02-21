from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from flask import Flask, render_template, request, abort

DEFAULT_REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"
REPORT_FILENAME = "validation_report_consolidated.json"


def create_app(report_dir: Path | None = None) -> Flask:
    app = Flask(__name__)
    app.config["REPORT_DIR"] = report_dir or DEFAULT_REPORT_DIR

    def _load_report() -> Dict[str, Any]:
        path = Path(app.config["REPORT_DIR"]) / REPORT_FILENAME
        if not path.exists():
            abort(404, description=f"Report not found at {path}")
        return json.loads(path.read_text(encoding="utf-8"))

    @app.template_filter("format_number")
    def format_number(value: int | float) -> str:
        if isinstance(value, float):
            return f"{value:,.2f}"
        return f"{value:,}"

    @app.route("/")
    def dashboard():
        report = _load_report()
        summary = report["summary"]
        metrics = report["metrics"]
        business = report.get("business_reports_by_file", {})
        load_result = report.get("load_result")

        files_summary = []
        for fid in sorted(business.keys(), key=int):
            br = business[fid]
            files_summary.append({
                "file_id": fid,
                "errors": br.get("error_count", 0),
                "warnings": br.get("warning_count", 0),
                "total": br.get("total_violations", 0),
                "rows": metrics.get("rows_processed_by_file", {}).get(fid, 0),
            })

        return render_template(
            "dashboard.html",
            summary=summary,
            metrics=metrics,
            files_summary=files_summary,
            load_result=load_result,
        )

    @app.route("/file/<file_id>")
    def file_detail(file_id: str):
        report = _load_report()
        business = report.get("business_reports_by_file", {})
        if file_id not in business:
            abort(404, description=f"No business report for file {file_id}")

        br = business[file_id]
        violations = br.get("violations", [])
        metrics = report["metrics"]
        rows = metrics.get("rows_processed_by_file", {}).get(file_id, 0)

        severity_filter = request.args.get("severity")
        rule_filter = request.args.get("rule")
        if severity_filter:
            violations = [v for v in violations if v.get("severity") == severity_filter]
        if rule_filter:
            violations = [v for v in violations if v.get("rule_name") == rule_filter]

        all_rules = sorted({v.get("rule_name", "") for v in br.get("violations", [])})

        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 50, type=int)
        total = len(violations)
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = max(1, min(page, total_pages))
        paginated = violations[(page - 1) * per_page: page * per_page]

        return render_template(
            "file_detail.html",
            file_id=file_id,
            report=br,
            violations=paginated,
            rows=rows,
            page=page,
            per_page=per_page,
            total=total,
            total_pages=total_pages,
            severity_filter=severity_filter,
            rule_filter=rule_filter,
            all_rules=all_rules,
        )

    @app.route("/structural")
    def structural():
        report = _load_report()
        issues = report.get("structural_issues", {})
        return render_template("structural.html", issues=issues)

    @app.route("/referential")
    def referential():
        report = _load_report()
        ref = report.get("referential_report") or {}
        violations = ref.get("violations", [])

        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 50, type=int)
        total = len(violations)
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = max(1, min(page, total_pages))
        paginated = violations[(page - 1) * per_page: page * per_page]

        return render_template(
            "referential.html",
            report=ref,
            violations=paginated,
            page=page,
            per_page=per_page,
            total=total,
            total_pages=total_pages,
        )

    @app.route("/load")
    def load():
        report = _load_report()
        load_result = report.get("load_result")
        if load_result is None:
            return render_template("load.html", load_result=None)
        return render_template("load.html", load_result=load_result)

    @app.route("/api/report")
    def api_report():
        report = _load_report()
        return report

    return app
