"""dmfr CLI — start and operate the edge gateway runtime."""
from __future__ import annotations
import asyncio, sys
from pathlib import Path
import click
from rich.console import Console

console = Console()

@click.group("dmfr")
def main() -> None:
    """DMFR — Decision Modeling Framework Runtime (Edge Gateway)."""

@main.command("start")
@click.option("--du-dir",    default="/etc/dmf/decisions")
@click.option("--mqtt-host", default="localhost",  show_default=True)
@click.option("--mqtt-port", default=1883,         show_default=True)
@click.option("--api-host",  default="127.0.0.1",  show_default=True)
@click.option("--api-port",  default=8765,         show_default=True)
@click.option("--no-mqtt",   is_flag=True, help="Disable MQTT (dev mode).")
@click.option("--log-level", default="INFO",
              type=click.Choice(["DEBUG","INFO","WARNING","ERROR"]),
              show_default=True)
def start_cmd(du_dir, mqtt_host, mqtt_port, api_host, api_port, no_mqtt, log_level):
    """Start the DMFR edge gateway runtime."""
    from dmfr.runtime import EdgeGatewayRuntime, RuntimeConfig
    config  = RuntimeConfig(
        du_directory=Path(du_dir), mqtt_host=mqtt_host,
        mqtt_port=mqtt_port, use_mqtt=not no_mqtt,
        api_host=api_host, api_port=api_port, log_level=log_level,
    )
    runtime = EdgeGatewayRuntime(config)
    async def _run():
        await runtime.start()
        await runtime.run_forever()
    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        console.print("\n[dim]Interrupted[/dim]")
    except Exception as exc:
        console.print(f"[red]Runtime error:[/red] {exc}")
        sys.exit(1)

@main.command("status")
@click.option("--api-host", default="127.0.0.1", show_default=True)
@click.option("--api-port", default=8765,         show_default=True)
def status_cmd(api_host, api_port):
    """Query a running DMFR instance."""
    import urllib.request, json
    base = f"http://{api_host}:{api_port}"
    try:
        with urllib.request.urlopen(f"{base}/health",    timeout=3) as r: health    = json.loads(r.read())
        with urllib.request.urlopen(f"{base}/decisions", timeout=3) as r: decisions = json.loads(r.read())
    except Exception as exc:
        console.print(f"[red]Cannot reach DMFR at {base}:[/red] {exc}"); sys.exit(1)
    console.print(f"\n[bold]DMFR[/bold]  {base}")
    console.print(f"  Status  [green]{health['status']}[/green]  loaded={health['loaded']}  active={health['active']}")
    for d in decisions:
        col = "green" if d["state"] == "ACTIVE" else "yellow"
        console.print(f"  [{col}]{d['state']:12}[/{col}]  {d['name']}  [dim]v{d['version']}  acts={d['activation_count']}[/dim]")
    console.print()
