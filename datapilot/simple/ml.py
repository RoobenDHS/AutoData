"""
datapilot ML Preprocessing Facade
--------------------------------
High-power preparation for machine learning models.
"""

from datapilot.core.api import auto_clean as _core_clean

def auto_ml_prep(source, output=None, **kwargs):
    """Automatically scales, encodes, and cleans for ML training."""
    return _core_clean(source, output, template="ml_preprocess", **kwargs)

