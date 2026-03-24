"""
datapilot Core API
-----------------
Consolidated API layer merging discovery, bootstrap, and one-liner helpers.
This is the internal implementation point for the 'Simple API' façade.
"""

from __future__ import annotations
import logging
from typing import Optional, Union, TYPE_CHECKING, List, Any
import pandas as pd

if TYPE_CHECKING:
    from datapilot.core.pipeline import PipelineResult

logger = logging.getLogger("datapilot")

def bootstrap() -> None:
    """Import all built-in modules to trigger self-registration."""
    import datapilot.connectors.file
    import datapilot.publishers.file
    import datapilot.processors.steps
    import datapilot.templates.basic_clean
    import datapilot.templates.analytics_cleaning
    import datapilot.templates.ml_preprocess
    import datapilot.templates.llm_processing

def auto_clean(
    source: Union[str, pd.DataFrame],
    output: Optional[str] = None,
    template: str = "basic_clean",
    **kwargs,
) -> "PipelineResult":
    """Internal implementation for one-line automation."""
    from datapilot.core.pipeline import Pipeline
    
    # Trigger registration
    bootstrap()
    
    custom_steps = kwargs.pop("steps", None)
    pipe = Pipeline(template=template, steps=custom_steps, step_params=kwargs)
    
    if isinstance(source, pd.DataFrame):
        pipe.set_source(df=source)
    else:
        pipe.set_source(type="file", path=str(source))
        
    if output:
        pipe.set_output(type="file", path=str(output))
    else:
        pipe.set_output(None)
        
    return pipe.run()

def analyze_dataset(data: Union[str, pd.DataFrame]):
    """Public wrapper for the Intelligence Advisor."""
    from datapilot.intelligence.advisor import analyze_dataset as _analyze
    return _analyze(data)

def plot_health(data: Union[str, pd.DataFrame], save_path: str = "data_health_report.png"):
    """Visual health check for datasets."""
    from datapilot.discovery import plot_health as _plot
    return _plot(data, save_path=save_path)

