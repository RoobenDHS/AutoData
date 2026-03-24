"""
datapilot Analytics Facade
-------------------------
Tailored formatting for Business Intelligence and Reporting.
"""

from datapilot.core.api import auto_clean as _core_clean

def auto_analytics(source, output=None, **kwargs):
    """Deduplicates, normalizes dates, and formats for analytics."""
    return _core_clean(source, output, template="analytics_cleaning", **kwargs)

