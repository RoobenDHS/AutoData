"""
datapilot Professional Business Facade
-------------------------------------
Streamlined, one-line helpers for target audience (ML Engineers, BI Analysts).
Wraps the core/api.py logic into a clean public package.
"""

from datapilot.core.api import auto_clean as _core_clean

def auto_clean(source, output=None, **kwargs):
    """The gold standard for one-line data cleaning."""
    return _core_clean(source, output, template="basic_clean", **kwargs)

