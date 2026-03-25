"""dmf-resolve CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich import box

from dmf.loader import load
from dmft.resolve.resolver import ResolutionError, Resolver

console = Console()


@click.command("dmf-resolve")
@click.argument("du_file", type=click.Path(exists=True))
@click.option("--context", "-c", required=True, type=click.Path(exists=True),
              help="JSON file of resolved input values.")
@click.option("--explain", is_flag=True, help="Include per-criterion rationale.")
@click.option("--dry-run", is_flag=True, help="Evaluate without emitting VerdictEvent.")
@click.option("--output", type=click.Choice(["human", "json"]),
              default="human", show_default=True)
def main(du_file: str, context: str, explain: bool, dry_run: bool, output: str) -> None:
    """
    Resolve a DMFL Decision Unit against a context and print the VerdictRecord.
    """
    # Load DU
    try:
        du = load(Path(du_file))
    except Exception as exc:
        console.print(f"[red]Error loading DU:[/red] {exc}")
        sys.exit(2)

    # Load context
    try:
        ctx = json.loads(Path(context).read_text(encoding="utf-8"))
    except Exception as exc:
        console.print(f"[red]Error loading context:[/red] {exc}")
        sys.exit(2)

    # Resolve
    resolver = Resolver()
    try:
        record = resolver.resolve(du, ctx)
    except ResolutionError as exc:
        console.print(f"[red]Resolution error:[/red] {exc}")
        sys.exit(1)

    if output == "json":
        click.echo(record.model_dump_json(indent=2))
        return

    # Human output
    verdict_color = {
        "PROCEED":  "green",
        "HOLD":     "yellow",
        "ESCALATE": "red",
        "ABORT":    "bright_red",
    }.get(record.verdict.value, "white")

    console.print(f"\n[bold]Decision Unit[/bold]  {du.name}")
    console.print(f"[dim]Version[/dim]       {du.version}")
    console.print(f"[dim]Timestamp[/dim]     {record.timestamp}")
    if dry_run:
        console.print("[dim](dry-run — no VerdictEvent emitted)[/dim]")

    console.print(
        f"\n[bold]VERDICT[/bold]       "
        f"[{verdict_color}]{record.verdict.value}[/{verdict_color}]"
    )
    console.print(f"[bold]Confidence[/bold]    {record.confidence:.4f}")

    tbl = Table(box=box.SIMPLE, show_header=True, padding=(0, 1))
    tbl.add_column("CRITERION",  style="dim", min_width=28)
    tbl.add_column("RESULT",     width=8)
    tbl.add_column("CONTRIB",    width=8)
    tbl.add_column("VALUE",      width=12)
    if explain:
        tbl.add_column("RATIONALE")

    for r in record.criteria_results:
        result_str = "[green]PASS[/green]" if r.passed else "[red]FAIL[/red]"
        row = [
            r.criterion_id,
            result_str,
            f"{r.contribution:.3f}",
            str(r.input_value)[:12],
        ]
        if explain:
            row.append(r.rationale)
        tbl.add_row(*row)

    console.print(tbl)

    if record.escalation_triggered:
        console.print(
            f"[yellow]Escalation[/yellow]   triggered  "
            f"reason={record.escalation_reason.value}"
        )
    if record.hard_blocked_by:
        console.print(f"[red]Hard block[/red]    criterion={record.hard_blocked_by}")

    console.print(f"[dim]TTL expires[/dim]   {record.ttl_expires_at}")
    console.print(f"[dim]Lineage ref[/dim]   {record.lineage_ref}")
    console.print(f"[dim]Context hash[/dim]  {record.context_hash[:16]}…\n")
