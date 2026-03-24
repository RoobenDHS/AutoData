"""
Business Analytics Template
---------------------------
Opinionated pipeline for formatting data for BI tools and reports.
"""

from datapilot.core.registry import register_template

@register_template("analytics_cleaning", description="Standard Business Analytics Pipeline.")
def analytics_cleaning_template(**params):
    """
    Standard Business Analytics Pipeline:
    1. Normalize Columns
    2. Format Dates (Universal Parser)
    3. Handle Missing Data (Interpolate IDs)
    4. Deduplicate
    5. Basic Aggregation (Optional, if group_by provided)
    """
    return [
        {"name": "normalize_columns"},
        {"name": "format_date", "params": {"dayfirst": True}},
        {"name": "handle_missing_data"},
        {"name": "deduplicate"},
        {"name": "basic_aggregation"},
    ]

