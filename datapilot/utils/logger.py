"""
datapilot Logger — Structured, Beautiful Observability
------------------------------------------------------
Uses `rich` for console output and the stdlib `logging` module for
structured log records.

Get the logger anywhere::

    from datapilot.utils.logger import get_logger
    log = get_logger()
    log.info("Hello from my step!")
"""

from __future__ import annotations

import logging
import sys
from typing import TYPE_CHECKING, List, Optional

from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich import box

if TYPE_CHECKING:
    from datapilot.core.pipeline import PipelineResult

_console = Console(highlight=False, safe_box=True)


class datapilotLogger:
    """Unified logger for the datapilot engine.

    Wraps both ``rich.Console`` for beautiful terminal output and
    Python's ``logging`` module for machine-readable records.

    Do **not** instantiate this directly — use :func:`get_logger`.
    """

    def __init__(self, name: str = "datapilot") -> None:
        self._name = name
        self._py_logger = logging.getLogger(name)
        if not self._py_logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(
                logging.Formatter("[%(levelname)s] %(name)s: %(message)s")
            )
            self._py_logger.addHandler(handler)
            self._py_logger.setLevel(logging.DEBUG)

    # ------------------------------------------------------------------
    # Core log methods (rich markup supported in message)
    # ------------------------------------------------------------------

    def info(self, message: str) -> None:
        _console.print(f"  [dim][i][/]  {message}")

    def success(self, message: str) -> None:
        _console.print(f"  [bold green][v][/]  {message}")

    def warning(self, message: str) -> None:
        _console.print(f"  [bold yellow][!][/]  {message}")
        self._py_logger.warning(self._strip_markup(message))

    def error(self, message: str) -> None:
        _console.print(f"  [bold red][x][/]  {message}")
        self._py_logger.error(self._strip_markup(message))

    def debug(self, message: str) -> None:
        self._py_logger.debug(self._strip_markup(message))

    # ------------------------------------------------------------------
    # Pipeline lifecycle helpers
    # ------------------------------------------------------------------

    def pipeline_start(self, template: Optional[str], source: str) -> None:
        _console.rule(
            f"[bold cyan]datapilot Pipeline[/]  "
            f"[dim]template=[/][cyan]{template or 'custom'}[/]  "
            f"[dim]source=[/][cyan]{source}[/]",
            style="dim",
            characters="-",
        )

    def step_start(self, name: str, attempt: int) -> None:
        suffix = f" [dim](retry {attempt})[/]" if attempt > 0 else ""
        _console.print(f"  [bold blue]>[/]  Running [cyan]{name}[/]{suffix}")

    def step_end(
        self,
        name: str,
        rows_in: int,
        rows_out: int,
        rows_edited: int,
        duration: float,
    ) -> None:
        delta = rows_out - rows_in
        delta_str = (
            f"[green]+{delta:,}[/]"
            if delta > 0
            else (f"[red]{delta:,}[/]" if delta < 0 else "[dim]0[/]")
        )
        edit_str = f" [yellow]~{rows_edited:,}[/]" if rows_edited > 0 else ""
        _console.print(
            f"  [bold green][v][/]  [cyan]{name}[/] "
            f"[dim]{rows_in:,} -> {rows_out:,} rows ({delta_str}{edit_str}) "
            f"in {duration:.3f}s[/]"
        )

    # ------------------------------------------------------------------
    # Final pipeline report
    # ------------------------------------------------------------------

    def print_report(self, result: "PipelineResult") -> None:
        _console.rule("[bold]Pipeline Report[/]", style="dim", characters="-")

        # Summary line
        state_str = (
            "[bold green]SUCCESS[/]"
            if result.success
            else "[bold red]FAILED[/]"
        )
        _console.print(
            f"\n  Status   : {state_str}\n"
            f"  Rows     : [bold]{result.rows_in:,}[/] -> [bold]{result.rows_out:,}[/] "
            f"([dim]{result.rows_out - result.rows_in:+,}[/])\n"
            f"  Duration : [bold]{result.total_duration_seconds:.3f}s[/]\n"
        )

        # Step table
        table = Table(
            "Step",
            "Status",
            "Rows In",
            "Rows Out",
            "Edited",
            "Duration",
            box=box.SIMPLE_HEAD,
            show_header=True,
            header_style="bold dim",
        )

        for r in result.step_reports:
            status = "[green][v][/]" if r.success else "[red][x][/]"
            table.add_row(
                f"[cyan]{r.name}[/]",
                status,
                f"{r.rows_in:,}",
                f"{r.rows_out:,}",
                f"{r.rows_edited:,}",
                f"{r.duration_seconds:.3f}s",
            )

        _console.print(table)

        # Warnings
        if result.warnings:
            _console.print("  [bold yellow]Warnings:[/]")
            for w in result.warnings:
                _console.print(f"  [yellow]  - {w}[/]")

        _console.rule(style="dim", characters="-")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _strip_markup(text: str) -> str:
        """Remove rich markup tags for plain-text logging."""
        import re
        return re.sub(r"\[/?[^\[\]]*\]", "", text)


_logger: Optional[datapilotLogger] = None


def get_logger() -> datapilotLogger:
    """Return the singleton datapilot logger."""
    global _logger
    if _logger is None:
        _logger = datapilotLogger()
    return _logger


def set_log_level(level: str) -> None:
    """Set the Python logging level (e.g. ``"DEBUG"``, ``"INFO"``)."""
    logger = get_logger()
    logger._py_logger.setLevel(getattr(logging, level.upper(), logging.INFO))

