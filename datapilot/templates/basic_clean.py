"""
basic_clean Template
--------------------
The simplest and fastest cleaning pipeline.
Suitable for quick one-off data cleaning tasks.

Steps:
    1. normalize_columns — standardize column names
    2. remove_nulls      — drop rows with too many nulls
    3. deduplicate       — remove duplicate rows
"""

from datapilot.core.registry import register_template

@register_template("basic_clean", description="Quick data cleaning: normalize names, remove high-null rows, and deduplicate.")
def basic_clean_template():
    return [
        "normalize_columns",
        "infer_types",
        "handle_missing_data",
        "deduplicate",
    ]

