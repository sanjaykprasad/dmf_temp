"""dmft-validate CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich import box

from dmf.loader import load_directory
from dmft.validate.validator import (
    Severity,
    ValidationResult,
    Validator,
    check_graph_integrity,
)

console = Console()
err_console = Console(stderr=True)


@click.command("dmf-validate")
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--mode",
    type=click.Choice(["strict", "lenient", "summary"]),
    default="strict",
    show_default=True,
    help="strict: fail on warnings. lenient: warnings only. summary: counts only.",
)
@click.option(
    "--output",
    type=click.Choice(["human", "json"]),
    default="human",
    show_default=True,
)
def main(path: str, mode: str, output: str) -> None:
    """
    Validate one or more DMFL Decision Unit files.

    PATH may be a single .dmf.yaml file or a directory.
    """
    p = Path(path)
    validator = Validator()
    strict = mode == "strict"
    results: list[ValidationResult] = []
    graph_issues = []

    if p.is_file():
        results.append(validator.validate(p, strict=strict))
    else:
        # Directory: validate all files, then run graph integrity check
        try:
            units = load_directory(p)
        except Exception:
            units = {}

        for yaml_file in sorted(p.glob("**/*.dmf.yaml")):
            results.append(validator.validate(yaml_file, strict=strict))

        if units:
            graph_issues = check_graph_integrity(units)

    # Determine overall pass/fail
    all_errors = [
        i for r in results for i in r.issues if i.severity == Severity.ERROR
    ] + [i for i in graph_issues if i.severity == Severity.ERROR]

    all_warnings = [
        i for r in results for i in r.issues if i.severity == Severity.WARNING
    ] + [i for i in graph_issues if i.severity == Severity.WARNING]

    passed = len(all_errors) == 0
    if mode == "strict":
        passed = passed and len(all_warnings) == 0

    if output == "json":
        out = {
            "passed": passed,
            "mode": mode,
            "files_checked": len(results),
            "total_errors": len(all_errors),
            "total_warnings": len(all_warnings),
            "results": [r.summary() for r in results],
            "graph_issues": [
                {
                    "severity": i.severity.value,
                    "code": i.code,
                    "message": i.message,
                }
                for i in graph_issues
            ],
        }
        click.echo(json.dumps(out, indent=2))
    else:
        _render_human(results, graph_issues, mode, passed)

    sys.exit(0 if passed else 1)


def _render_human(
    results: list[ValidationResult],
    graph_issues: list,
    mode: str,
    passed: bool,
) -> None:
    for r in results:
        status = "[green]✓ PASS[/green]" if r.valid else "[red]✗ FAIL[/red]"
        console.print(f"\n{status}  [bold]{r.path}[/bold]")
        if r.du_name:
            console.print(f"      {r.du_name}  [dim]({r.du_id})[/dim]")

        if r.issues:
            tbl = Table(box=box.SIMPLE, show_header=True, padding=(0, 1))
            tbl.add_column("SEV",   style="dim", width=8)
            tbl.add_column("CODE",  style="cyan", width=10)
            tbl.add_column("MESSAGE")
            tbl.add_column("FIELD", style="dim")
            for issue in r.issues:
                sev_style = "red" if issue.severity == Severity.ERROR else "yellow"
                tbl.add_row(
                    f"[{sev_style}]{issue.severity.value}[/{sev_style}]",
                    issue.code,
                    issue.message,
                    issue.field_path,
                )
            console.print(tbl)

    if graph_issues:
        console.print("\n[bold]Graph integrity[/bold]")
        for issue in graph_issues:
            sev_style = "red" if issue.severity == Severity.ERROR else "yellow"
            console.print(
                f"  [{sev_style}]{issue.severity.value}[/{sev_style}]  "
                f"[cyan]{issue.code}[/cyan]  {issue.message}"
            )

    total_files = len(results)
    failed = sum(1 for r in results if not r.valid)
    console.print(
        f"\n{'[green]PASSED[/green]' if passed else '[red]FAILED[/red]'}  "
        f"{total_files} file(s) checked  "
        f"{failed} failed  "
        f"mode={mode}"
    )
