from __future__ import annotations

import argparse
from pathlib import Path

from rich.bar import Bar
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from orchestrator import load_pipeline_config, run_pipeline
from orchestrator.models import PipelineResult

console = Console()


# ── Pretty-print summary ─────────────────────────────────────────────────────

def _status(errors: int, warnings: int) -> Text:
    if errors:
        return Text("✖", style="bold red")
    if warnings:
        return Text("⚠", style="bold yellow")
    return Text("✔", style="bold green")


def _detail(errors: int, warnings: int, err_label: str = "errores", warn_label: str = "warnings") -> Text:
    if not errors and not warnings:
        return Text("sin problemas", style="green")
    parts = Text()
    if errors:
        parts.append(f"{err_label}: ", style="dim")
        parts.append(str(errors), style="bold red")
    if warnings:
        if errors:
            parts.append(", ")
        parts.append(f"{warn_label}: ", style="dim")
        parts.append(str(warnings), style="bold yellow")
    return parts


def print_summary(result: PipelineResult) -> None:
    m = result.metrics

    # ── Status banner ─────────────────────────────────────────────────────
    if result.success:
        banner = Panel(
            Text("✔  PIPELINE EXITOSO", style="bold white", justify="center"),
            style="green",
            expand=True,
            title="ASC VALIDATION PIPELINE",
            title_align="center",
            subtitle=f"modo {result.mode} · {m.duration_seconds:.2f}s",
            subtitle_align="center",
        )
    else:
        banner = Panel(
            Text("✖  PIPELINE CON ERRORES", style="bold white", justify="center"),
            style="red",
            expand=True,
            title="ASC VALIDATION PIPELINE",
            title_align="center",
            subtitle=f"modo {result.mode} · {m.duration_seconds:.2f}s",
            subtitle_align="center",
        )
    console.print()
    console.print(banner)

    # ── General metrics ───────────────────────────────────────────────────
    total_rows = sum(m.rows_processed_by_file.values())

    metrics_table = Table.grid(padding=(0, 2))
    metrics_table.add_column(style="dim", justify="right")
    metrics_table.add_column(style="bold")
    metrics_table.add_row("Archivos procesados", str(m.files_processed))
    metrics_table.add_row("Filas totales", f"{total_rows:,}")
    metrics_table.add_row("Duración", f"{m.duration_seconds:.2f}s")
    metrics_table.add_row("Modo", result.mode)
    console.print(Panel(metrics_table, title="Métricas generales", border_style="dim"))

    # ── Rows per file (bar chart) ─────────────────────────────────────────
    if m.rows_processed_by_file:
        file_table = Table(box=None, show_header=True, padding=(0, 1), expand=True)
        file_table.add_column("Archivo", style="cyan", no_wrap=True)
        file_table.add_column("Filas", justify="right", style="bold")
        file_table.add_column("", ratio=1)

        max_rows = max(m.rows_processed_by_file.values()) or 1
        for fid in sorted(m.rows_processed_by_file, key=int):
            rows = m.rows_processed_by_file[fid]
            bar = Bar(size=rows, begin=0, end=max_rows, color="cyan", bgcolor="grey23")
            file_table.add_row(f"{fid}.asc", f"{rows:,}", bar)

        console.print(Panel(file_table, title="Filas por archivo", border_style="dim"))

    # ── Validation results ────────────────────────────────────────────────
    val_table = Table(box=None, show_header=False, padding=(0, 2))
    val_table.add_column(width=3)
    val_table.add_column(style="bold", min_width=14)
    val_table.add_column()

    se = m.structural_issue_count
    val_table.add_row(_status(se, 0), "Estructural", _detail(se, 0))

    re_, rw = m.referential_error_count, m.referential_warning_count
    val_table.add_row(_status(re_, rw), "Referencial", _detail(re_, rw))

    be, bw = m.business_error_count, m.business_warning_count
    val_table.add_row(_status(be, bw), "Negocio", _detail(be, bw))

    if result.load_result is not None:
        lr = result.load_result
        ls = lr.get("success", False)
        loaded = lr.get("tables_loaded", 0)
        failed = lr.get("tables_failed", 0)
        load_detail = Text()
        load_detail.append("tablas: ", style="dim")
        load_detail.append(str(loaded), style="bold")
        if failed:
            load_detail.append(", fallidas: ", style="dim")
            load_detail.append(str(failed), style="bold red")
        if lr.get("dry_run"):
            load_detail.append(" (dry-run)", style="yellow")
        icon = _status(0 if ls else 1, 0)
        val_table.add_row(icon, "Carga BD", load_detail)

    console.print(Panel(val_table, title="Resultados de validación", border_style="dim"))

    # ── Report paths ──────────────────────────────────────────────────────
    if result.consolidated_report_paths or result.log_path:
        paths_table = Table.grid(padding=(0, 2))
        paths_table.add_column(style="dim", justify="right")
        paths_table.add_column(style="cyan")
        for fmt, path in result.consolidated_report_paths.items():
            paths_table.add_row(fmt.upper(), path)
        if result.log_path:
            paths_table.add_row("LOG", result.log_path)
        console.print(Panel(paths_table, title="Archivos generados", border_style="dim"))

    # ── Report viewer command ─────────────────────────────────────────────
    report_dir = None
    for p in result.consolidated_report_paths.values():
        report_dir = str(Path(p).parent)
        break

    cmd = "uv run run_report_viewer.py"
    if report_dir and report_dir != "reports":
        cmd += f" --report-dir {report_dir}"

    console.print()
    console.print(
        Panel(
            Text(cmd, style="bold white"),
            title="Ver reporte en navegador",
            border_style="yellow",
            expand=False,
            padding=(1, 3),
        )
    )
    console.print()


# ── CLI ───────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run ASC validation pipeline (phases 2-6).")
    parser.add_argument("--input-dir", type=Path, required=True, help="Directory containing ASC files.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/pipeline_config.yaml"),
        help="Pipeline config YAML path.",
    )
    parser.add_argument(
        "--business-config",
        type=Path,
        default=Path("config/validation_rules.yaml"),
        help="Business validation rules YAML path.",
    )
    parser.add_argument(
        "--no-business-rules",
        action="store_true",
        help="Skip business rules validation (structural and referential only).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional output directory for consolidated reports.",
    )
    parser.add_argument(
        "--mode",
        choices=["strict", "permissive"],
        default=None,
        help="Override error handling mode from config.",
    )
    parser.add_argument(
        "--load-to-db",
        action="store_true",
        help="Enable Supabase loading stage after validations.",
    )
    parser.add_argument(
        "--load-mode",
        choices=["insert", "upsert"],
        default=None,
        help="Override load mode (insert/upsert).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Override loader batch size.",
    )
    parser.add_argument(
        "--dry-run-load",
        action="store_true",
        help="Dry run for loader stage (no writes).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Output raw JSON instead of the summary (legacy behavior).",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    config = load_pipeline_config(args.config)
    if args.mode is not None:
        config.error_handling.mode = args.mode

    result = run_pipeline(
        input_dir=args.input_dir,
        config=config,
        output_dir=args.output_dir,
        business_rules_path=None if args.no_business_rules else args.business_config,
        load_to_db=args.load_to_db,
        load_mode=args.load_mode,
        batch_size=args.batch_size,
        dry_run_load=args.dry_run_load,
    )

    if args.json_output:
        import json
        print(json.dumps(result.to_dict(), ensure_ascii=True, indent=2))
    else:
        print_summary(result)

    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
