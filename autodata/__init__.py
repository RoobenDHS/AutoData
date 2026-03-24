"""
AutoData — Lightweight Intelligent Data Automation Engine
==========================================================

The simplest way to automate your data pipelines.

Quick start::

    from autodata import auto_clean
    auto_clean("data.csv", "clean_data.csv")

Or use the Pipeline class::

    from autodata import Pipeline

    pipe = Pipeline(template="analytics_cleaning")
    pipe.set_source(type="file", path="data.csv")
    pipe.set_output(type="file", path="clean.csv")
    pipe.run()
"""

# Version
from autodata.version import __version__

# Core Engine
from autodata.core.pipeline import Pipeline, PipelineResult

# Simplified API (The Public Facade)
from autodata.simple.auto import auto_clean
from autodata.simple.ml import auto_ml_prep
from autodata.simple.analytics import auto_analytics

# Intelligence Advisor
from autodata.core.api import analyze_dataset

__all__ = [
    "Pipeline",
    "PipelineResult",
    "auto_clean",
    "auto_ml_prep",
    "auto_analytics",
    "analyze_dataset",
    "__version__",
]
