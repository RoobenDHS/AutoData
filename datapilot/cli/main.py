"""
datapilot CLI
-------------
Entry point: `datapilot`

Commands::

    datapilot run <pipeline.yaml>   Run a pipeline from a YAML config
    datapilot info                  Show version, templates, and steps
    datapilot profile <file>        Print a data profile for a file

Usage example::

    datapilot run examples/cli_pipeline.yaml
    datapilot profile sales.csv
    datapilot info
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from datapilot.version import __version__

console = Console()


@click.group()
@click.version_option(__version__, "--version", "-V", message="datapilot %(version)s")
def cli() -> None:
    """datapilot — Lightweight Intelligent Data Automation Engine.

    Run one-command data pipelines. No config required.
    """


# ──────────────────────────────────────────────────────────────────────
# datapilot run
# ──────────────────────────────────────────────────────────────────────

@cli.command("run")
@click.argument("config_file", type=click.Path(exists=True, dir_okay=False))
@click.option("--dry-run", is_flag=True, help="Compile the pipeline without executing it.")
def run_command(config_file: str, dry_run: bool) -> None:
    """Run a pipeline defined in CONFIG_FILE (YAML).

    \b
    Example:
        datapilot run pipeline.yaml
        datapilot run examples/cli_pipeline.yaml --dry-run
    """
    # Ensure built-ins are registered
    _bootstrap()

    from datapilot.utils.config import ConfigManager
    from datapilot.core.pipeline import Pipeline

    cfg = ConfigManager.load(config_file)

    template     = cfg.get("template", "basic_clean")
    source_cfg   = cfg.get("source", {})
    output_cfg   = cfg.get("output", {})
    steps        = cfg.get("steps", None)
    max_retries  = int(cfg.get("max_retries", 1))
    step_params  = cfg.get("step_params", {})

    # Resolve flat shorthand format
    if "path" in source_cfg and "type" not in source_cfg:
        source_cfg["type"] = "file"
    if "path" in output_cfg and "type" not in output_cfg:
        output_cfg["type"] = "file"

    if dry_run:
        from datapilot.core.compiler import PipelineCompiler
        nodes = PipelineCompiler().compile(steps=steps, template=template, step_params=step_params)
        console.print(f"\n[bold cyan]Dry run[/] — {len(nodes)} step(s) would execute:\n")
        for i, n in enumerate(nodes, 1):
            console.print(f"  [dim]{i}.[/] [cyan]{n.name}[/]  {n.params or ''}")
        console.print()
        return

    pipe = Pipeline(
        template=template if not steps else None,
        steps=steps,
        max_retries=max_retries,
        step_params=step_params,
    )
    pipe.set_source(**source_cfg)
    pipe.set_output(**output_cfg)
    result = pipe.run()

    sys.exit(0 if result.success else 1)


# ──────────────────────────────────────────────────────────────────────
# datapilot info
# ──────────────────────────────────────────────────────────────────────

@cli.command("info")
def info_command() -> None:
    """Show version, registered templates, and available steps."""
    _bootstrap()

    from datapilot.templates.registry import TemplateRegistry
    from datapilot.processors.registry import StepRegistry
    from datapilot.connectors.base import ConnectorRegistry
    from datapilot.publishers.base import PublisherRegistry
    from rich.table import Table
    from rich import box

    console.rule(f"[bold cyan]datapilot[/] [dim]v{__version__}[/]", style="dim")

    # Templates table
    tpl_table = Table("Template", "Description", box=box.SIMPLE_HEAD, header_style="bold dim")
    for name, tpl in TemplateRegistry.all().items():
        step_count = len(tpl.steps)
        tpl_table.add_row(f"[cyan]{name}[/]", f"{tpl.description} ({step_count} steps)")

    console.print("\n[bold]Built-in Templates[/]")
    console.print(tpl_table)

    # Steps list
    steps = StepRegistry.list()
    console.print(f"\n[bold]Registered Steps[/] ({len(steps)})")
    for s in steps:
        console.print(f"  [cyan]•[/] {s}")

    # Connectors + Publishers
    console.print(
        f"\n[bold]Connectors[/]  : {', '.join(ConnectorRegistry.list())}\n"
        f"[bold]Publishers[/]  : {', '.join(PublisherRegistry.list())}\n"
    )
    console.rule(style="dim")


# ──────────────────────────────────────────────────────────────────────
# datapilot profile
# ──────────────────────────────────────────────────────────────────────

@cli.command("profile")
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
def profile_command(file: str) -> None:
    """Print a data profile for FILE (CSV or JSON).

    \b
    Example:
        datapilot profile sales.csv
        datapilot profile data.json
    """
    _bootstrap()

    from datapilot.connectors.file import FileConnector
    from datapilot.utils.profiler import DataProfiler

    connector = FileConnector(path=file)
    connector.connect()
    df = connector.read()
    connector.close()

    profiler = DataProfiler()
    report = profiler.profile(df)
    profiler.print_report(report)


# ──────────────────────────────────────────────────────────────────────
# Bootstrap helper — ensures all built-ins are registered
# ──────────────────────────────────────────────────────────────────────

@cli.command("version")
def version_command() -> None:
    """Print the version of datapilot."""
    console.print(f"datapilot [bold cyan]v{__version__}[/]")


@cli.command("analyze")
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
def analyze_command(file: str) -> None:
    """Run the Intelligence Advisor on a dataset."""
    _bootstrap()
    from datapilot.intelligence.advisor import analyze_dataset
    analyze_dataset(file)


# ──────────────────────────────────────────────────────────────────────
# Bootstrap helper — ensures all built-ins are registered
# ──────────────────────────────────────────────────────────────────────

def _bootstrap() -> None:
    """Import all modules that self-register built-ins."""
    import datapilot.connectors.file      # noqa: F401
    import datapilot.publishers.file      # noqa: F401
    import datapilot.processors.steps     # noqa: F401
    import datapilot.templates.basic_clean        # noqa: F401
    import datapilot.templates.analytics_cleaning # noqa: F401
    import datapilot.templates.ml_preprocess      # noqa: F401
    import datapilot.templates.llm_processing     # noqa: F401


if __name__ == "__main__":
    cli()

