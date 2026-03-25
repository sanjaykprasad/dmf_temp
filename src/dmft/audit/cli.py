"""dmf-audit CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich import box

from dmf.models import Verdict
from dmft.audit.store import AuditStore, DEFAULT_STORE_PATH

console = Console()


@click.group("dmf-audit")
@click.option("--store", default=str(DEFAULT_STORE_PATH),
              help="Path to the audit NDJSON store.", show_default=True)
@click.pass_context
def main(ctx: click.Context, store: str) -> None:
    """Query verdict history and health metrics."""
    ctx.ensure_object(dict)
    ctx.obj["store"] = AuditStore(Path(store))


@main.command("query")
@click.option("--decision-id", default=None)
@click.option("--verdict", default=None,
              type=click.Choice(["PROCEED", "HOLD", "ESCALATE", "ABORT", "any"]),
              default="any")
@click.option("--since", default=None, help="ISO 8601 lower bound.")
@click.option("--until", default=None, help="ISO 8601 upper bound.")
@click.option("--escalated-only", is_flag=True)
@click.option("--output", type=click.Choice(["human", "json"]),
              default="human", show_default=True)
@click.pass_context
def query_cmd(
    ctx: click.Context,
    decision_id: str | None,
    verdict: str,
    since: str | None,
    until: str | None,
    escalated_only: bool,
    output: str,
) -> None:
    """Query verdict history."""
    store: AuditStore = ctx.obj["store"]

    v_filter = Verdict(verdict) if verdict != "any" else None
    records = store.query(
        decision_id    = decision_id,
        verdict        = v_filter,
        since          = since,
        until          = until,
        escalated_only = escalated_only,
    )

    if output == "json":
        click.echo(json.dumps([r.model_dump() for r in records], indent=2))
        return

    console.print(f"\n[bold]{len(records)} record(s)[/bold]")
    if not records:
        console.print("[dim]No records match the query.[/dim]\n")
        return

    tbl = Table(box=box.SIMPLE, show_header=True, padding=(0, 1))
    tbl.add_column("TIMESTAMP",     style="dim", width=24)
    tbl.add_column("DECISION",      min_width=20)
    tbl.add_column("VERDICT",       width=10)
    tbl.add_column("CONFIDENCE",    width=10)
    tbl.add_column("ESCALATED",     width=10)

    VERDICT_COLOR = {
        "PROCEED":  "green",
        "HOLD":     "yellow",
        "ESCALATE": "red",
        "ABORT":    "bright_red",
    }

    for r in records:
        col = VERDICT_COLOR.get(r.verdict.value, "white")
        tbl.add_row(
            r.timestamp[:19],
            r.decision_id[:20],
            f"[{col}]{r.verdict.value}[/{col}]",
            f"{r.confidence:.3f}",
            "✓" if r.escalation_triggered else "",
        )
    console.print(tbl)


@main.command("health")
@click.option("--decision-id", default=None)
@click.option("--window", default="P7D", show_default=True)
@click.option("--output", type=click.Choice(["human", "json"]),
              default="human", show_default=True)
@click.pass_context
def health_cmd(
    ctx: click.Context,
    decision_id: str | None,
    window: str,
    output: str,
) -> None:
    """Compute decision health metrics."""
    store: AuditStore = ctx.obj["store"]
    metrics = store.health(decision_id=decision_id, window=window)

    if output == "json":
        click.echo(json.dumps(metrics.to_dict(), indent=2))
        return

    console.print(f"\n[bold]Health metrics[/bold]  window={window}")
    if decision_id:
        console.print(f"[dim]decision_id[/dim]  {decision_id}")

    console.print(f"\nTotal activations    {metrics.total_activations}")

    for v, count in metrics.verdict_distribution.items():
        pct = count / metrics.total_activations * 100 if metrics.total_activations else 0
        col = {"PROCEED": "green", "HOLD": "yellow",
               "ESCALATE": "red", "ABORT": "bright_red"}.get(v, "white")
        console.print(f"  [{col}]{v:10}[/{col}]  {count:4d}  ({pct:.1f}%)")

    console.print(f"\nEscalation rate      {metrics.escalation_rate:.1%}")
    console.print(f"Avg confidence       {metrics.avg_confidence:.4f}")
    console.print(
        f"Confidence P10/P50/P90  "
        f"{metrics.confidence_p10:.3f} / {metrics.confidence_p50:.3f} / {metrics.confidence_p90:.3f}"
    )
    console.print(f"Hard block events    {metrics.hard_block_count}\n")
