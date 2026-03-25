"""dmf-diff CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich import box

from dmf.loader import load
from dmft.diff.differ import BumpLevel, Differ

console = Console()

BUMP_COLOR = {
    BumpLevel.MAJOR: "red",
    BumpLevel.MINOR: "yellow",
    BumpLevel.PATCH: "cyan",
    BumpLevel.NONE:  "dim",
}


@click.command("dmf-diff")
@click.argument("v1_file", type=click.Path(exists=True))
@click.argument("v2_file", type=click.Path(exists=True))
@click.option("--output", type=click.Choice(["human", "json"]),
              default="human", show_default=True)
@click.option("--gate", is_flag=True,
              help="CI mode: exit 1 if breaking changes detected.")
def main(v1_file: str, v2_file: str, output: str, gate: bool) -> None:
    """
    Compare two versions of a DMFL Decision Unit.

    V1_FILE  original version
    V2_FILE  new version
    """
    try:
        v1 = load(Path(v1_file))
        v2 = load(Path(v2_file))
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(2)

    result = Differ().diff(v1, v2, v1_path=v1_file, v2_path=v2_file)

    if output == "json":
        click.echo(json.dumps(result.to_dict(), indent=2))
    else:
        bump     = result.recommended_bump
        bump_col = BUMP_COLOR[bump]

        console.print(f"\n[bold]dmf-diff[/bold]  {v1.name}")
        console.print(f"  v1  {v1.version}  ({v1_file})")
        console.print(f"  v2  {v2.version}  ({v2_file})")
        console.print(
            f"\nRecommended bump  [{bump_col}]{bump.value}[/{bump_col}]"
        )

        if not result.changes:
            console.print("\n[dim]No changes detected.[/dim]")
        else:
            tbl = Table(box=box.SIMPLE, show_header=True, padding=(0, 1))
            tbl.add_column("BUMP",        width=8)
            tbl.add_column("FIELD",       style="cyan", min_width=36)
            tbl.add_column("DESCRIPTION")
            tbl.add_column("V1",          style="dim", max_width=20)
            tbl.add_column("V2",          style="dim", max_width=20)

            for change in sorted(
                result.changes, key=lambda c: c.bump.value
            ):
                col = BUMP_COLOR[change.bump]
                tbl.add_row(
                    f"[{col}]{change.bump.value}[/{col}]",
                    change.field_path,
                    change.description,
                    str(change.v1_value)[:20],
                    str(change.v2_value)[:20],
                )
            console.print(tbl)

        gate_result = "FAIL" if result.has_breaking_changes else "PASS"
        gate_color  = "red" if result.has_breaking_changes else "green"
        console.print(
            f"\nGate  [{gate_color}]{gate_result}[/{gate_color}]  "
            f"{len(result.changes)} change(s)  "
            f"{sum(1 for c in result.changes if c.bump == BumpLevel.MAJOR)} breaking\n"
        )

    if gate and result.has_breaking_changes:
        sys.exit(1)
