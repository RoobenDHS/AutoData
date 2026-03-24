"""
Data Profiler — Intelligence Hook
-----------------------------------
Provides a snapshot profile of a DataFrame: shape, dtypes,
null rates, basic statistics, and cardinality.

This is the intelligence-ready hook for future datapilot AI features
(transformation suggestions, anomaly detection, smart type inference).

Usage::

    from datapilot.utils.profiler import DataProfiler

    profiler = DataProfiler()
    report = profiler.profile(df)
    profiler.print_report(report)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich import box

_console = Console(highlight=False)


@dataclass
class ColumnProfile:
    """Profile of a single column."""

    name: str
    dtype: str
    null_count: int
    null_pct: float
    unique_count: int
    sample_values: List[Any] = field(default_factory=list)
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None


@dataclass
class DataProfile:
    """Full dataset profile.

    Attributes:
        row_count: Total number of rows.
        column_count: Total number of columns.
        columns: Per-column profiles.
        memory_mb: Approximate memory usage in megabytes.
    """

    row_count: int
    column_count: int
    columns: List[ColumnProfile]
    memory_mb: float


class DataProfiler:
    """Compute a descriptive profile of a DataFrame.

    This is datapilot's intelligence-ready hook — the output feeds
    into future smart-suggestion and anomaly-detection features.

    Example::

        from datapilot.utils.profiler import DataProfiler

        profiler = DataProfiler()
        report = profiler.profile(df)
        profiler.print_report(report)
    """

    def profile(self, df: pd.DataFrame) -> DataProfile:
        """Compute a :class:`DataProfile` for *df*.

        Args:
            df: Input DataFrame.

        Returns:
            :class:`DataProfile` with per-column statistics.
        """
        columns: List[ColumnProfile] = []
        for col in df.columns:
            series = df[col]
            null_count = int(series.isnull().sum())
            null_pct = null_count / len(df) if len(df) > 0 else 0.0
            unique_count = int(series.nunique(dropna=True))
            sample = series.dropna().head(3).tolist()

            col_profile = ColumnProfile(
                name=col,
                dtype=str(series.dtype),
                null_count=null_count,
                null_pct=null_pct,
                unique_count=unique_count,
                sample_values=sample,
            )

            if pd.api.types.is_numeric_dtype(series):
                col_profile.mean = float(series.mean()) if not series.isnull().all() else None
                col_profile.std  = float(series.std())  if not series.isnull().all() else None
                col_profile.min  = float(series.min())  if not series.isnull().all() else None
                col_profile.max  = float(series.max())  if not series.isnull().all() else None

            columns.append(col_profile)

        return DataProfile(
            row_count=len(df),
            column_count=len(df.columns),
            columns=columns,
            memory_mb=df.memory_usage(deep=True).sum() / 1_048_576,
        )

    def print_report(self, profile: DataProfile) -> None:
        """Pretty-print a :class:`DataProfile` to the terminal."""
        _console.rule("[bold cyan]datapilot Data Profile[/]", style="dim")
        _console.print(
            f"\n  Rows     : [bold]{profile.row_count:,}[/]\n"
            f"  Columns  : [bold]{profile.column_count}[/]\n"
            f"  Memory   : [bold]{profile.memory_mb:.2f} MB[/]\n"
        )

        table = Table(
            "Column",
            "Type",
            "Nulls",
            "Null %",
            "Unique",
            "Min",
            "Max",
            "Sample",
            box=box.SIMPLE_HEAD,
            header_style="bold dim",
        )

        for col in profile.columns:
            null_style = "red" if col.null_pct > 0.5 else ("yellow" if col.null_pct > 0.1 else "green")
            table.add_row(
                f"[cyan]{col.name}[/]",
                f"[dim]{col.dtype}[/]",
                str(col.null_count),
                f"[{null_style}]{col.null_pct:.0%}[/]",
                str(col.unique_count),
                f"{col.min:.2f}" if col.min is not None else "[dim]—[/]",
                f"{col.max:.2f}" if col.max is not None else "[dim]—[/]",
                str(col.sample_values[:2]),
            )

        _console.print(table)
        _console.rule(style="dim")

