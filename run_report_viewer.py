"""Launch the validation report dashboard.

Usage:
    python run_report_viewer.py [--report-dir REPORTS_DIR] [--port PORT] [--host HOST]

By default it reads the consolidated JSON report from ./reports/ and serves
the dashboard at http://localhost:5000.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from webapp.app import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description="Validation report dashboard")
    parser.add_argument(
        "--report-dir",
        type=Path,
        default=Path("reports"),
        help="Directory containing validation_report_consolidated.json",
    )
    parser.add_argument("--port", type=int, default=5000, help="Port to serve on")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--debug", action="store_true", help="Enable Flask debug mode")
    args = parser.parse_args()

    app = create_app(report_dir=args.report_dir.resolve())
    print(f"Report viewer → http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
