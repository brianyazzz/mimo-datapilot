"""CLI entry point for MiMo DataPilot."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table as RichTable

from .config import DataPilotConfig
from .engine import DataPilotEngine

console = Console()

BANNER = """[bold cyan]
╔══════════════════════════════════════════╗
║       📊 MiMo DataPilot v2.0.0          ║
║   AI-Powered Data Intelligence Platform  ║
║       Powered by Xiaomi MiMo            ║
╚══════════════════════════════════════════╝[/bold cyan]
"""


@click.group()
@click.option("--config", "-c", default="datapilot.yaml", help="Path to config file")
@click.option("--mock", "-m", is_flag=True, help="Use mock mode (no real DB/AI)")
@click.pass_context
def main(ctx: click.Context, config: str, mock: bool) -> None:
    """MiMo DataPilot — AI-Powered Data Intelligence Platform."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config
    ctx.obj["mock"] = mock


@main.command()
@click.pass_context
def analyze(ctx: click.Context) -> None:
    """Run full analysis pipeline."""
    console.print(BANNER)
    cfg = _load_config(ctx)
    engine = DataPilotEngine(cfg)

    with console.status("[bold green]Running full analysis pipeline..."):
        report = engine.run_full_pipeline()

    console.print(f"\n[bold]Database:[/bold] {report.database}")
    console.print(f"[bold]Tables Analyzed:[/bold] {report.tables_analyzed}")
    console.print(f"[bold]Queries Reviewed:[/bold] {report.queries_reviewed}")
    console.print(f"[bold]Optimizations Found:[/bold] {report.optimizations_found}")
    console.print(f"[bold]Quality Score:[/bold] {report.quality_score:.0f}/100")
    console.print(f"\n[bold]AI Summary:[/bold]\n{report.ai_summary}")

    if report.recommendations:
        console.print("\n[bold yellow]Top Recommendations:[/bold yellow]")
        for i, rec in enumerate(report.recommendations, 1):
            console.print(f"  {i}. {rec}")

    engine.cleanup()
    console.print("\n[bold green]✓ Analysis complete![/bold green]")


@main.command()
@click.pass_context
def schema(ctx: click.Context) -> None:
    """Run schema review."""
    console.print(BANNER)
    cfg = _load_config(ctx)
    engine = DataPilotEngine(cfg)

    with console.status("[bold green]Analyzing schema..."):
        issues = engine.run_schema_only()

    table = RichTable(title="Schema Analysis Results")
    table.add_column("Severity", style="bold")
    table.add_column("Category")
    table.add_column("Table")
    table.add_column("Message")

    severity_style = {"critical": "bold red", "warning": "yellow", "info": "cyan"}
    for issue in issues:
        style = severity_style.get(issue.severity, "white")
        table.add_row(
            f"[{style}]{issue.severity}[/{style}]",
            issue.category,
            issue.table,
            issue.message,
        )

    console.print(table)
    engine.cleanup()


@main.command()
@click.argument("query", default="")
@click.pass_context
def optimize(ctx: click.Context, query: str) -> None:
    """Optimize a SQL query."""
    console.print(BANNER)
    if not query:
        console.print("[yellow]No query provided. Using sample queries...[/yellow]")

    cfg = _load_config(ctx)
    engine = DataPilotEngine(cfg)
    engine.connect()

    if query:
        queries_to_optimize = [query]
    else:
        queries_to_optimize = [q.sql for q in engine.connector.get_queries()]

    for q in queries_to_optimize:
        result = engine.run_optimize(q)
        console.print(f"\n[bold]Original:[/bold]\n{result.original_query[:200]}")
        console.print(f"\n[bold green]Optimized:[/bold green]\n{result.optimized_query[:200]}")
        console.print(f"[bold]Improvement:[/bold] {result.improvement_pct:.0f}%")
        console.print(f"[bold]Savings:[/bold] {result.estimated_savings}")
        if result.suggestions:
            console.print("[bold yellow]Suggestions:[/bold yellow]")
            for s in result.suggestions:
                console.print(f"  • {s}")
        console.print("─" * 60)

    engine.cleanup()


@main.command()
@click.pass_context
def quality(ctx: click.Context) -> None:
    """Run quality checks."""
    console.print(BANNER)
    cfg = _load_config(ctx)
    engine = DataPilotEngine(cfg)

    with console.status("[bold green]Running quality checks..."):
        checks = engine.run_quality()

    table = RichTable(title="Quality Check Results")
    table.add_column("Check", style="bold")
    table.add_column("Table")
    table.add_column("Column")
    table.add_column("Status")
    table.add_column("Message")

    status_style = {"pass": "bold green", "fail": "bold red", "warn": "yellow"}
    for check in checks:
        style = status_style.get(check.status, "white")
        table.add_row(
            check.check_type,
            check.table,
            check.column,
            f"[{style}]{check.status}[/{style}]",
            check.message[:80],
        )

    console.print(table)
    engine.cleanup()


@main.command()
@click.pass_context
def lineage(ctx: click.Context) -> None:
    """Build data lineage graph."""
    console.print(BANNER)
    cfg = _load_config(ctx)
    engine = DataPilotEngine(cfg)

    with console.status("[bold green]Building lineage graph..."):
        nodes = engine.run_lineage()

    console.print(f"\n[bold]Lineage Nodes Found:[/bold] {len(nodes)}\n")
    for node in nodes:
        icon = {"source": "📥", "transform": "⚙️", "target": "📤"}.get(node.node_type, "📄")
        deps = f" ← [{', '.join(node.dependencies)}]" if node.dependencies else ""
        console.print(f"  {icon} [{node.node_type}] {node.name}{deps}")

    mermaid = engine.lineage_builder.generate_mermaid(nodes)
    console.print(f"\n[bold]Mermaid Diagram:[/bold]\n```\n{mermaid}\n```")
    engine.cleanup()


@main.command()
@click.pass_context
def init(ctx: click.Context) -> None:
    """Generate sample configuration file."""
    sample_config = """# MiMo DataPilot Configuration
mimo:
  api_key: ""
  base_url: "https://api.mimo.xiaomi.com/v1"
  model: "mimo-v2.5-pro"
  max_tokens: 4096
  temperature: 0.1

connector:
  db_type: postgres
  host: localhost
  port: 5432
  database: mydb
  user: admin
  password: ""
  mock: true

analyzer:
  enable_schema_review: true
  enable_query_optimization: true
  enable_lineage: true
  enable_quality_checks: true
  enable_documentation: true
  enable_cost_analysis: true
  max_wide_table_columns: 50
  null_ratio_threshold: 0.3
  freshness_days: 7

output:
  format: markdown
  output_dir: ./reports
  include_sql: true
  verbose: false
"""
    path = Path("datapilot.yaml")
    path.write_text(sample_config)
    console.print(f"[bold green]✓ Configuration written to {path}[/bold green]")


@main.command()
def version() -> None:
    """Show version information."""
    console.print("[bold]MiMo DataPilot v2.0.0[/bold]")
    console.print("Powered by Xiaomi MiMo")
    console.print("Python " + sys.version.split()[0])


def _load_config(ctx: click.Context) -> DataPilotConfig:
    config_path = ctx.obj.get("config_path", "datapilot.yaml")
    mock = ctx.obj.get("mock", False)
    cfg = DataPilotConfig.from_yaml(config_path)
    if mock:
        cfg.connector.mock = True
    return cfg


if __name__ == "__main__":
    main()
