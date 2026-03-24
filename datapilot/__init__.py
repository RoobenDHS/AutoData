"""
datapilot — Lightweight Intelligent Data Automation Engine
==========================================================

The simplest way to automate your data pipelines.

Quick start::

    from datapilot import auto_clean
    auto_clean("data.csv", "clean_data.csv")

Or use the Pipeline class::

    from datapilot import Pipeline

    pipe = Pipeline(template="analytics_cleaning")
    pipe.set_source(type="file", path="data.csv")
    pipe.set_output(type="file", path="clean.csv")
    pipe.run()
"""

# Version
from datapilot.version import __version__

# Core Engine
from datapilot.core.pipeline import Pipeline, PipelineResult

# Simplified API (The Public Facade)
from datapilot.simple.auto import auto_clean
from datapilot.simple.ml import auto_ml_prep
from datapilot.simple.analytics import auto_analytics

# Intelligence Advisor
from datapilot.core.api import analyze_dataset

__all__ = [
    "Pipeline",
    "PipelineResult",
    "auto_clean",
    "auto_ml_prep",
    "auto_analytics",
    "analyze_dataset",
    "__version__",
]

