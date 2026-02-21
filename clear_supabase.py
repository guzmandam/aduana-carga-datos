"""
Vacía todas las tablas ASC en Supabase, respetando el orden de FK
(hijos primero, padres al final) para evitar errores de integridad referencial.

Uso:
    uv run clear_supabase.py
    uv run clear_supabase.py --dry-run
    uv run clear_supabase.py --tables 551 552 553
"""
from __future__ import annotations

import argparse
import sys
from typing import Dict, List

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
from rich.table import Table
from rich.text import Text

from db.schemas import get_fk_graph, load_registry
from db.supabase_conn import get_supabase_client
from loaders.table_mapper import file_id_to_table_name

load_dotenv()
console = Console()


def _build_delete_order(registry: Dict) -> List[str]:
    """Topological order parents→children, luego se invierte para borrar hijos primero."""
    graph = get_fk_graph(registry=registry)
    all_ids = sorted(registry["tables"].keys(), key=int)

    indegree: Dict[str, int] = {fid: 0 for fid in all_ids}
    edges: Dict[str, List[str]] = {fid: [] for fid in all_ids}
    for child, parents in graph.items():
        if child not in indegree:
            continue
        for parent in parents:
            if parent not in indegree:
                continue
            edges[parent].append(child)
            indegree[child] += 1

    queue = sorted([f for f, d in indegree.items() if d == 0], key=int)
    load_order: List[str] = []
    while queue:
        current = queue.pop(0)
        load_order.append(current)
        for nxt in sorted(edges[current], key=int):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
        queue = sorted(set(queue), key=int)

    if len(load_order) != len(all_ids):
        missing = [f for f in all_ids if f not in load_order]
        load_order.extend(sorted(missing, key=int))

    # Invertir: hijos primero para respetar FK al borrar
    return list(reversed(load_order))


def clear_tables(file_ids: List[str], *, dry_run: bool) -> None:
    registry = load_registry()
    delete_order = _build_delete_order(registry)

    # Filtrar solo los file_ids solicitados, manteniendo el orden correcto
    ordered = [fid for fid in delete_order if fid in set(file_ids)]

    if not ordered:
        console.print("[yellow]No hay tablas que coincidan con los IDs especificados.[/yellow]")
        return

    # Mostrar plan
    plan_table = Table(title="Tablas a vaciar", box=None, show_header=True, padding=(0, 2))
    plan_table.add_column("#", style="dim", justify="right")
    plan_table.add_column("file_id", style="cyan")
    plan_table.add_column("tabla en Supabase", style="bold")
    for i, fid in enumerate(ordered, 1):
        plan_table.add_row(str(i), fid, file_id_to_table_name(fid))
    console.print(plan_table)

    if dry_run:
        console.print(Panel(
            Text("DRY-RUN: no se escribirá nada en Supabase.", style="bold yellow", justify="center"),
            border_style="yellow",
        ))
    else:
        console.print()
        if not Confirm.ask(
            f"[bold red]¿Confirmas borrar TODOS los datos de {len(ordered)} tabla(s)?[/bold red]",
            default=False,
        ):
            console.print("[dim]Operación cancelada.[/dim]")
            sys.exit(0)

    client = None if dry_run else get_supabase_client(require_service_role=True)

    results: List[Dict] = []
    console.print()
    for fid in ordered:
        table_name = file_id_to_table_name(fid)
        status = "dry_run"
        rows_deleted = 0
        error: str | None = None

        if not dry_run:
            try:
                # Patente es str NOT NULL en todas las tablas; gte("") matchea todas las filas
                response = client.table(table_name).delete().gte("Patente", "").execute()
                rows_deleted = len(response.data) if response.data else 0
                status = "ok"
            except Exception as exc:  # noqa: BLE001
                status = "error"
                error = str(exc)

        icon = {
            "ok": "[green]✔[/green]",
            "dry_run": "[yellow]~[/yellow]",
            "error": "[red]✖[/red]",
        }.get(status, "?")
        detail = f"[dim]{error}[/dim]" if error else (f"{rows_deleted} filas" if status == "ok" else "dry-run")
        console.print(f"  {icon}  [cyan]{fid}[/cyan]  [dim]{table_name}[/dim]  {detail}")
        results.append({"fid": fid, "status": status, "rows_deleted": rows_deleted, "error": error})

    console.print()
    errors = [r for r in results if r["status"] == "error"]
    total_deleted = sum(r["rows_deleted"] for r in results)

    if dry_run:
        console.print(Panel(
            f"Simulación completa. Se habrían vaciado [bold]{len(ordered)}[/bold] tabla(s).",
            border_style="yellow",
            title="DRY-RUN",
        ))
    elif errors:
        console.print(Panel(
            f"[red]Completado con {len(errors)} error(s).[/red] "
            f"Filas borradas: [bold]{total_deleted:,}[/bold]",
            border_style="red",
            title="Resultado",
        ))
        sys.exit(1)
    else:
        console.print(Panel(
            f"[green]✔ Tablas vaciadas exitosamente.[/green]  "
            f"Filas borradas: [bold]{total_deleted:,}[/bold]",
            border_style="green",
            title="Resultado",
        ))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Vacía todas las tablas ASC en Supabase (respeta orden de FK)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra el plan sin borrar nada en Supabase.",
    )
    parser.add_argument(
        "--tables",
        nargs="+",
        metavar="FILE_ID",
        help="Vaciar solo estas tablas (ej: --tables 551 552). Por defecto vacía todas.",
    )
    args = parser.parse_args()

    registry = load_registry()
    all_ids = list(registry["tables"].keys())
    target_ids = args.tables if args.tables else all_ids

    # Validar IDs especificados
    unknown = [t for t in target_ids if t not in all_ids]
    if unknown:
        console.print(f"[red]IDs desconocidos: {unknown}[/red]")
        console.print(f"IDs válidos: {sorted(all_ids, key=int)}")
        return 1

    console.print()
    console.print(Panel(
        Text("ASC — VACIAR TABLAS SUPABASE", style="bold white", justify="center"),
        style="red" if not args.dry_run else "yellow",
        expand=False,
    ))
    console.print()

    clear_tables(target_ids, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
