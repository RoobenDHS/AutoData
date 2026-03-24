"""
Pipeline — The Heart of datapilot
---------------------------------
The main developer-facing class. Opinionated, simple, and powerful.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd

from datapilot.core.compiler import PipelineCompiler
from datapilot.core.registry import StepRegistry, TemplateRegistry
from datapilot.core.runtime import PipelineRuntime, PipelineState, RuntimeResult
from datapilot.core.api import bootstrap
from datapilot.exceptions.base import PipelineError, TemplateError
from datapilot.utils.logger import get_logger


@dataclass
class PipelineResult:
    """Final result returned after a pipeline run.

    Attributes:
        success: Whether the pipeline completed without errors.
        state: Final :class:`~datapilot.core.runtime.PipelineState`.
        rows_in: Row count of the input dataset.
        rows_out: Row count of the output dataset.
        total_duration_seconds: Wall-clock time for the full run.
        warnings: Non-fatal warnings emitted during processing.
        step_reports: Per-step breakdown of execution stats.
        error: Error message if the pipeline failed.
    """

    success: bool
    state: str
    rows_in: int
    rows_out: int
    total_duration_seconds: float
    warnings: List[str]
    step_reports: List[Any]
    error: Optional[str] = None
    df: Optional[pd.DataFrame] = None

    def __str__(self) -> str:
        status = "[v] SUCCESS" if self.success else "[x] FAILED"
        return (
            f"PipelineResult({status} | "
            f"{self.rows_in:,} -> {self.rows_out:,} rows | "
            f"{self.total_duration_seconds:.2f}s)"
        )


class Pipeline:
    """datapilot Pipeline — configure once, run anywhere.

    Supports template-based or explicit-step-based pipelines.

    Args:
        template: Name of a built-in template
            (``"basic_clean"``, ``"analytics_cleaning"``, ``"ml_preprocess"``).
        steps: Explicit step list overriding the template.
            Each item can be a step name string or a dict like
            ``{"name": "type_cast", "params": {"columns": {"age": "int"}}}``.
        max_retries: Retry count for each step on failure. Default ``1``.
        max_workers: Thread-pool size for parallel step groups. Default ``4``.
        step_params: Global params forwarded to every step. Useful for
            passing common kwargs without repeating them per step.

    Example — template usage::

        pipe = Pipeline(template="analytics_cleaning")
        pipe.set_source(type="file", path="sales.csv")
        pipe.set_output(type="file", path="clean.csv")
        result = pipe.run()

    Example — explicit steps::

        pipe = Pipeline(steps=["normalize_columns", "remove_nulls"])
        pipe.set_source(type="file", path="data.csv")
        pipe.set_output(type="file", path="out.csv")
        pipe.run()
    """

    def __init__(
        self,
        steps: Optional[List[Any]] = None,
        template: Optional[str] = None,
        max_retries: int = 1,
        max_workers: int = 4,
        step_params: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> None:
        """Initialize the pipeline with steps or a template."""
        # Trigger registration
        bootstrap()

        if not template and not steps:
            template = "basic_clean"  # Opinionated default

        self._template = template
        self._steps = steps
        self._step_params = step_params or {}
        self._max_retries = max_retries
        self._max_workers = max_workers

        self._source_config: Optional[Dict[str, Any]] = None
        self._output_config: Optional[Dict[str, Any]] = None
        self._source_df: Optional[pd.DataFrame] = None
        self._output_to_memory: bool = False
        self._last_result: Optional[PipelineResult] = None

        self._logger = get_logger()
        self._compiler = PipelineCompiler()
        self._runtime = PipelineRuntime(
            max_retries=max_retries, max_workers=max_workers
        )

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def set_source(self, type: str = "file", path: str = "", df: Optional[pd.DataFrame] = None, **kwargs) -> "Pipeline":
        """Configure the data source.
        
        Args:
            type: Connector type (e.g., "file") or a path to a file.
            path: Path to the source file (if *type* is a connector name).
            df: Optional pre-loaded DataFrame to use as source.
            **kwargs: Extra connector options.
        """
        if df is not None:
            self._source_df = df
            self._source_config = {"type": "memory"}
        else:
            if isinstance(type, str) and "." in type and not path:
                path = type
                type = "file"
            self._source_config = {"type": type, "path": path, **kwargs}
        return self

    def set_output(self, type: str = "file", path: str = "", **kwargs) -> "Pipeline":
        """Configure the output destination.

        Args:
            type: Publisher type (e.g., "file") or a path to a file.
            path: Path to write (if *type* is a publisher name). Use ``None`` for in-memory.
            **kwargs: Extra publisher options.
        """
        if type is None:
            self._output_to_memory = True
            self._output_config = {"type": "memory"}
        else:
            if isinstance(type, str) and "." in type and not path:
                path = type
                type = "file"
            self._output_config = {"type": type, "path": path, **kwargs}
        return self

    def add_step(self, name: str, **params) -> "Pipeline":
        """Append a step to the pipeline (adds to any existing step list).

        Args:
            name: Registered step name.
            **params: Step parameters.

        Returns:
            ``self`` for chaining.
        """
        if self._steps is None:
            self._steps = []
        self._steps.append({"name": name, "params": params})
        return self

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def run(self) -> PipelineResult:
        """Execute the full pipeline and return results.

        Raises:
            RuntimeError: If source or output has not been configured.
            ValueError: If the template or a step is not found.

        Returns:
            :class:`PipelineResult` with success flag, row counts, and warnings.
        """
        if not self._source_config and self._source_df is None:
            raise RuntimeError(
                "No source configured. Call pipeline.set_source() first."
            )
        if not self._output_config and not self._output_to_memory:
            raise RuntimeError(
                "No output configured. Call pipeline.set_output() first."
            )

        self._logger.pipeline_start(
            template=self._template, source=self._source_config.get("path", "")
        )

        # -- Load data -------------------------------------------------
        df = self._load_source()
        self._logger.info(
            f"Loaded [bold]{len(df):,}[/] rows x "
            f"[bold]{len(df.columns)}[/] columns from "
            f"[cyan]{self._source_config.get('path', 'memory')}[/]"
        )

        # -- Optimize Runtime ------------------------------------------
        from datapilot.core.optimizer import RuntimeOptimizer
        optimizer = RuntimeOptimizer(df=df)
        strategy = optimizer.decide_strategy()
        
        if strategy.memory_save_mode:
            self._logger.info("[yellow]Memory Safety Mode Enabled[/] (Large dataset detected)")
            
        # Update runtime settings based on optimizer
        if strategy.use_sequential:
            self._runtime.max_workers = 1 

        # -- Validate source -------------------------------------------
        self._run_validation(df)

        # -- Compile DAG -----------------------------------------------
        nodes = self._compiler.compile(
            steps=self._steps,
            template=self._template,
            step_params=self._step_params,
        )

        # -- Execute ---------------------------------------------------
        runtime_result: RuntimeResult = self._runtime.execute(df, nodes)

        # -- Publish output if successful ------------------------------
        if runtime_result.state == PipelineState.SUCCESS:
            self._publish_output(runtime_result)

        # -- Build final result ----------------------------------------
        result = PipelineResult(
            success=runtime_result.state == PipelineState.SUCCESS,
            state=runtime_result.state.value,
            rows_in=runtime_result.rows_in,
            rows_out=runtime_result.rows_out,
            total_duration_seconds=runtime_result.total_duration_seconds,
            warnings=runtime_result.warnings,
            step_reports=runtime_result.step_reports,
            error=runtime_result.error,
            df=getattr(runtime_result, "_final_df", None),
        )
        self._last_result = result
        self._logger.print_report(result)
        return result

    def get_report(self) -> Optional[PipelineResult]:
        """Return the result of the last :meth:`run` call, or ``None``."""
        return self._last_result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_source(self) -> pd.DataFrame:
        """Load data from the configured source."""
        if self._source_df is not None:
            return self._source_df

        from datapilot.connectors.registry import ConnectorRegistry

        cfg = self._source_config
        connector_cls = ConnectorRegistry.get(cfg["type"])
        if connector_cls is None:
            raise ValueError(
                f"Unknown connector type '{cfg['type']}'. "
                f"Available: {', '.join(ConnectorRegistry.list())}"
            )
        connector = connector_cls(**{k: v for k, v in cfg.items() if k != "type"})
        connector.connect()
        df = connector.read()
        connector.close()
        return df

    def _run_validation(self, df: pd.DataFrame) -> None:
        from datapilot.validators.schema import NullThresholdValidator

        result = NullThresholdValidator(threshold=0.8).validate(df)
        for warning in result.warnings:
            self._logger.warning(warning)

    def _publish_output(self, runtime_result: RuntimeResult) -> None:
        """Write the processed DataFrame to its destination."""
        if self._output_to_memory:
            return
            
        from datapilot.publishers.registry import PublisherRegistry

        # Reconstruct the final df by re-running steps is expensive;
        # instead runtime_result carries rows_out count. We need the actual df.
        # Re-execute is wasteful; instead we store df inside runtime_result.
        # Design note: RuntimeResult is extended with _final_df for publisher.
        final_df = getattr(runtime_result, "_final_df", None)
        if final_df is None:
            self._logger.warning(
                "Output DataFrame not available — skipping publish."
            )
            return

        cfg = self._output_config
        pub_cls = PublisherRegistry.get(cfg["type"])
        if pub_cls is None:
            raise ValueError(
                f"Unknown publisher type '{cfg['type']}'. "
                f"Available: {', '.join(PublisherRegistry.list())}"
            )
        publisher = pub_cls()
        out_path = cfg["path"]
        publisher.publish(final_df, out_path, **{k: v for k, v in cfg.items() if k not in ("type", "path")})
        self._logger.info(f"Output written to [cyan]{out_path}[/]")

