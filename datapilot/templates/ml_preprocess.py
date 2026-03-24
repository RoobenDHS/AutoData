"""
ML Preprocess Template
-----------------------
Opinionated pipeline for preparing training datasets.
"""

from datapilot.core.registry import register_template

@register_template("ml_preprocess", description="Standard Machine Learning Preprocessing Pipeline.")
def ml_preprocess_template(**params):
    """
    Standard Machine Learning Preprocessing Pipeline:
    1. Normalize Columns
    2. Infer Types
    3. Handle Missing Data (Smart IDs + Row Removal)
    4. Outlier Detection (IQR Clipping)
    5. Categorical Encoding (Label Encoding)
    6. Numeric Scaling (MinMax)
    """
    return [
        {"name": "normalize_columns"},
        {"name": "infer_types"},
        {"name": "handle_missing_data"},
        {
            "name": "outlier_detection", 
            "params": {"method": "iqr", "action": "clip"}
        },
        {"name": "encode_categorical"},
        {"name": "scale_numeric", "params": {"method": "minmax"}},
    ]

