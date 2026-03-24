"""
AutoData CLI
-------------
Entry point: `autodata`

Commands::

    autodata run <pipeline.yaml>   Run a pipeline from a YAML config
    autodata info                  Show version, templates, and steps
    autodata profile <file>        Print a data profile for a file

Usage example::

    autodata run examples/cli_pipeline.yaml
    autodata profile sales.csv
    autodata info
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from autodata.version import __version__

console = Console()


@click.group()
@click.version_option(__version__, "--version", "-V", message="AutoData %(version)s")
def cli() -> None:
    """AutoData — Lightweight Intelligent Data Automation Engine.

    Run one-command data pipelines. No config required.
    """


# ──────────────────────────────────────────────────────────────────────
# autodata run
# ──────────────────────────────────────────────────────────────────────

@cli.command("run")
@click.argument("config_file", type=click.Path(exists=True, dir_okay=False))
@click.option("--dry-run", is_flag=True, help="Compile the pipeline without executing it.")
def run_command(config_file: str, dry_run: bool) -> None:
    """Run a pipeline defined in CONFIG_FILE (YAML).

    \b
    Example:
        autodata run pipeline.yaml
        autodata run examples/cli_pipeline.yaml --dry-run
    """
    # Ensure built-ins are registered
    _bootstrap()

    from autodata.utils.config import ConfigManager
    from autodata.core.pipeline import Pipeline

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
        from autodata.core.compiler import PipelineCompiler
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
# autodata info
# ──────────────────────────────────────────────────────────────────────

@cli.command("info")
def info_command() -> None:
    """Show version, registered templates, and available steps."""
    _bootstrap()

    from autodata.templates.registry import TemplateRegistry
    from autodata.processors.registry import StepRegistry
    from autodata.connectors.base import ConnectorRegistry
    from autodata.publishers.base import PublisherRegistry
    from rich.table import Table
    from rich import box

    console.rule(f"[bold cyan]AutoData[/] [dim]v{__version__}[/]", style="dim")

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
# autodata profile
# ──────────────────────────────────────────────────────────────────────

@cli.command("profile")
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
def profile_command(file: str) -> None:
    """Print a data profile for FILE (CSV or JSON).

    \b
    Example:
        autodata profile sales.csv
        autodata profile data.json
    """
    _bootstrap()

    from autodata.connectors.file import FileConnector
    from autodata.utils.profiler import DataProfiler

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
    """Print the version of AutoData."""
    console.print(f"AutoData [bold cyan]v{__version__}[/]")


@cli.command("analyze")
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
def analyze_command(file: str) -> None:
    """Run the Intelligence Advisor on a dataset."""
    _bootstrap()
    from autodata.intelligence.advisor import analyze_dataset
    analyze_dataset(file)


# ──────────────────────────────────────────────────────────────────────
# Bootstrap helper — ensures all built-ins are registered
# ──────────────────────────────────────────────────────────────────────

def _bootstrap() -> None:
    """Import all modules that self-register built-ins."""
    import autodata.connectors.file      # noqa: F401
    import autodata.publishers.file      # noqa: F401
    import autodata.processors.steps     # noqa: F401
    import autodata.templates.basic_clean        # noqa: F401
    import autodata.templates.analytics_cleaning # noqa: F401
    import autodata.templates.ml_preprocess      # noqa: F401
    import autodata.templates.llm_processing     # noqa: F401


if __name__ == "__main__":
    cli()
