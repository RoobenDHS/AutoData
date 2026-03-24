"""
Built-in Processing Steps
--------------------------
All built-in steps auto-register themselves on import.
Each step follows the standard signature::

    def step_name(df: pd.DataFrame, **params) -> pd.DataFrame

Steps are intentionally short, focused, well-documented, and opinionated.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from datapilot.core.registry import register_step

logger = logging.getLogger("datapilot")


# ──────────────────────────────────────────────────────────────────────
# 1. normalize_columns
# ──────────────────────────────────────────────────────────────────────

@register_step("normalize_columns")
def normalize_columns(df: pd.DataFrame, **params) -> pd.DataFrame:
    """Normalize column names: strip whitespace, lowercase, replace spaces with underscores.

    This is always the recommended first step in any pipeline.

    Args:
        df: Input DataFrame.

    Returns:
        DataFrame with cleaned column names.

    Example column renames:
        ``"  First Name  "`` → ``"first_name"``
        ``"Sale Price"`` → ``"sale_price"``
    """
    df = df.copy()
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
        .str.replace(r"[^\w]", "_", regex=True)
        .str.replace(r"_+", "_", regex=True)
        .str.strip("_")
    )
    return df


# ──────────────────────────────────────────────────────────────────────
# 2. infer_types
# ──────────────────────────────────────────────────────────────────────

@register_step("infer_types")
def infer_types(df: pd.DataFrame, **params) -> pd.DataFrame:
    """Automatically detect and cast column types (Integer, Float, Date)."""
    df = df.copy()
    for col in df.columns:
        # Use king check
        if df[col].dtype.kind not in 'OS': # Object or String
            continue
            
        # -- 1. Try Numeric ---------------------------
        stripped = df[col].astype(str).str.strip()
        numeric_series = pd.to_numeric(stripped, errors="coerce")
        
        non_null_count = df[col].notnull().sum()
        if non_null_count > 0 and (numeric_series.notnull().sum() / non_null_count) > 0.9:
            try:
                if (numeric_series.dropna() % 1 == 0).all():
                    df[col] = numeric_series.round().astype("Int64")
                else:
                    df[col] = numeric_series
                continue
            except Exception:
                pass

        # -- 2. Try Date ------------------------------
        temp_df = format_date(pd.DataFrame({"c": df[col]}), columns=["c"])
        if temp_df["c"].dtype.kind in "M":
             parsed_count = temp_df["c"].notnull().sum()
             if parsed_count / max(non_null_count, 1) > 0.5:
                 df[col] = temp_df["c"]

    return df


# ──────────────────────────────────────────────────────────────────────
# 3. remove_nulls
# ──────────────────────────────────────────────────────────────────────

@register_step("remove_nulls")
def remove_nulls(
    df: pd.DataFrame,
    threshold: float = 0.0,
    subset: Optional[List[str]] = None,
    **params,
) -> pd.DataFrame:
    """Remove rows where the fraction of null values exceeds *threshold*.

    Args:
        df: Input DataFrame.
        threshold: Maximum allowed null fraction per row (0–1). Default ``0.0`` (Strict).
            Rows with *more* nulls than this ratio are dropped.
            A threshold of ``0.0`` drops any row with at least one null.
        subset: Column names to consider. ``None`` considers all columns.

    Returns:
        DataFrame with high-null rows dropped.
    """
    df = df.copy()
    cols = subset or list(df.columns)
    null_fraction = df[cols].isnull().mean(axis=1)
    before = len(df)
    df = df[null_fraction <= threshold]
    dropped = before - len(df)
    if dropped:
        logger.debug(f"remove_nulls: dropped {dropped:,} rows (threshold={threshold})")
    return df


# ──────────────────────────────────────────────────────────────────────
# 3. fill_nulls
# ──────────────────────────────────────────────────────────────────────

@register_step("fill_nulls")
def fill_nulls(
    df: pd.DataFrame,
    strategy: str = "mean",
    fill_value: Optional[Any] = None,
    columns: Optional[List[str]] = None,
    **params,
) -> pd.DataFrame:
    """Fill null values using a strategy or a fixed value.

    Args:
        df: Input DataFrame.
        strategy: One of ``"auto"``, ``"mean"``, ``"median"``, ``"mode"``, ``"value"``, ``"interpolate"``.
            ``"auto"`` (default) uses a sensible default based on column type 
            (0 for numbers, "N/A" for strings).
            ``"interpolate"`` uses linear interpolation.
        fill_value: The value to use when ``strategy="value"``.
        columns: Columns to fill. ``None`` applies to all applicable columns.

    Returns:
        DataFrame with nulls filled.
    """
    df = df.copy()
    strategy = strategy or "auto"
    target_cols = columns or list(df.columns)

    for col in target_cols:
        if col not in df.columns:
            continue
        if df[col].isnull().sum() == 0:
            continue

        if strategy == "auto":
            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(0)
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                continue  # NaT is standard for datetime
            else:
                df[col] = df[col].fillna("N/A")
        elif strategy == "mean":
            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].mean())
        elif strategy == "median":
            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
        elif strategy == "mode":
            mode = df[col].mode()
            if not mode.empty:
                df[col] = df[col].fillna(mode[0])
        elif strategy == "interpolate":
            try:
                # Interpolate only works well on numeric or time-like
                df[col] = df[col].interpolate(method="linear")
            except Exception:
                pass # Fallback to doing nothing if not interpolatable
        elif strategy == "value":
            if fill_value is not None:
                df[col] = df[col].fillna(fill_value)
        else:
            raise ValueError(
                f"fill_nulls: unknown strategy '{strategy}'. "
                "Choose from: auto, mean, median, mode, value."
            )
    return df


# ──────────────────────────────────────────────────────────────────────
# 4. handle_missing_data
# ──────────────────────────────────────────────────────────────────────

@register_step("handle_missing_data")
def handle_missing_data(
    df: pd.DataFrame, 
    id_patterns: Optional[List[str]] = None, 
    **params
) -> pd.DataFrame:
    """Smart null handling: interpolate IDs, then remove rows with nulls everywhere else.
    
    This fulfills the requirement: "IDs missing means interpolate. Other missing means remove row."
    
    Args:
        df: Input DataFrame.
        id_patterns: Substrings to identify ID columns. Default: ["id", "uid", "index", "pk", "uuid"].
    """
    df = df.copy()
    # Refined patterns: avoid 'no' matching 'price_no'
    patterns = id_patterns or ["id", "uid", "index", "pk", "uuid", "key", "name"]
    
    # 1. Identify ID columns
    id_cols = []
    for c in df.columns:
        c_low = c.lower()
        is_id = any(p in c_low for p in patterns)
        # Handle 'no' separately to avoid 'not', 'price_no', etc.
        if not is_id and ("_no" in c_low or c_low == "no" or c_low.startswith("no_")):
            is_id = True
        
        # PRICE is NEVER an ID
        if "price" in c_low:
            is_id = False
            
        if is_id:
            id_cols.append(c)
            
    non_id_cols = [c for c in df.columns if c not in id_cols]
    
    # 2. Convert empty/whitespace strings to NaN for all columns to ensure strictness
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].astype(str).str.strip().replace("", np.nan)

    if id_cols:
        logger.debug(f"handle_missing_data: Interpolating/Filling IDs in {id_cols}")
        for col in id_cols:
            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].interpolate(method="linear")
            else:
                df[col] = df[col].fillna("UNKNOWN_ID")
        
    # 2. Strict removal ONLY for non-ID columns
    # Requirement: "Apart from unique id columns, if any has missing values, remove row"
    before = len(df)
    if non_id_cols:
        df = remove_nulls(df, threshold=0.0, subset=non_id_cols)
        dropped = before - len(df)
        if dropped:
            logger.info(f"handle_missing_data: Dropped {dropped:,} rows with non-ID nulls.")
    
    return df


# ──────────────────────────────────────────────────────────────────────
# 5. type_cast
# ──────────────────────────────────────────────────────────────────────

@register_step("type_cast")
def type_cast(
    df: pd.DataFrame,
    columns: Optional[Dict[str, str]] = None,
    **params,
) -> pd.DataFrame:
    """Cast DataFrame columns to specified data types.

    Args:
        df: Input DataFrame.
        columns: Mapping of column name → target dtype string.
            Supported dtypes: ``int``, ``float``, ``str``, ``bool``,
            ``datetime``, ``category``.

    Returns:
        DataFrame with columns cast to the requested types.

    Example::

        type_cast(df, columns={"age": "int", "price": "float", "name": "str"})
    """
    if not columns:
        return df

    df = df.copy()
    type_map = {
        "int":      "Int64",   # nullable integer
        "float":    "float64",
        "str":      "string",
        "bool":     "boolean", # nullable boolean
        "category": "category",
    }

    for col, dtype_str in columns.items():
        if col not in df.columns:
            logger.warning(f"type_cast: column '{col}' not found — skipping.")
            continue
        try:
            if dtype_str == "datetime":
                df[col] = pd.to_datetime(df[col], errors="coerce")
            else:
                target = type_map.get(dtype_str, dtype_str)
                df[col] = df[col].astype(target)
        except Exception as exc:
            logger.warning(
                f"type_cast: could not cast '{col}' to '{dtype_str}': {exc}"
            )
    return df


# ──────────────────────────────────────────────────────────────────────
# 5. deduplicate
# ──────────────────────────────────────────────────────────────────────

@register_step("deduplicate")
def deduplicate(
    df: pd.DataFrame,
    subset: Optional[List[str]] = None,
    keep: str = "first",
    **params,
) -> pd.DataFrame:
    """Remove duplicate rows.

    Args:
        df: Input DataFrame.
        subset: Column names to consider when identifying duplicates.
            ``None`` uses all columns.
        keep: Which duplicate to keep — ``"first"`` (default), ``"last"``,
            or ``False`` to drop all duplicates.

    Returns:
        DataFrame with duplicates removed.
    """
    before = len(df)
    df = df.drop_duplicates(subset=subset, keep=keep)  # type: ignore[arg-type]
    removed = before - len(df)
    if removed:
        logger.debug(f"deduplicate: removed {removed:,} duplicate rows")
    return df


# ──────────────────────────────────────────────────────────────────────
# 6. basic_aggregation
# ──────────────────────────────────────────────────────────────────────

@register_step("basic_aggregation")
def basic_aggregation(
    df: pd.DataFrame,
    group_by: Optional[Union[str, List[str]]] = None,
    aggregations: Optional[Dict[str, str]] = None,
    **params,
) -> pd.DataFrame:
    """Aggregate the DataFrame using group-by + agg operations.

    If no ``group_by`` is specified, returns the DataFrame unchanged.

    Args:
        df: Input DataFrame.
        group_by: Column name(s) to group by.
        aggregations: Mapping of ``column → aggfunc`` (e.g. ``{"sales": "sum"}``).
            Supported agg functions: ``sum``, ``mean``, ``count``, ``min``, ``max``,
            ``std``, ``median``, ``first``, ``last``.

    Returns:
        Aggregated DataFrame, or the original if *group_by* is not set.
    """
    if not group_by:
        logger.debug("basic_aggregation: no group_by specified — step skipped.")
        return df

    df = df.copy()
    agg_funcs = aggregations or {}

    if agg_funcs:
        result = df.groupby(group_by, as_index=False).agg(agg_funcs)
    else:
        # Default: count all columns
        result = df.groupby(group_by, as_index=False).size()

    return result


# ──────────────────────────────────────────────────────────────────────
# 7. rename_columns
# ──────────────────────────────────────────────────────────────────────

@register_step("rename_columns")
def rename_columns(
    df: pd.DataFrame,
    mapping: Optional[Dict[str, str]] = None,
    **params,
) -> pd.DataFrame:
    """Rename specific columns via an explicit mapping.

    Args:
        df: Input DataFrame.
        mapping: Dict of ``{"old_name": "new_name"}``.

    Returns:
        DataFrame with columns renamed.
    """
    if not mapping:
        return df
    return df.rename(columns=mapping)


# ──────────────────────────────────────────────────────────────────────
# 8. select_columns
# ──────────────────────────────────────────────────────────────────────

@register_step("select_columns")
def select_columns(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    **params,
) -> pd.DataFrame:
    """Keep only the specified columns.

    Args:
        df: Input DataFrame.
        columns: List of column names to retain. Unknown columns are ignored.

    Returns:
        DataFrame with only the selected columns.
    """
    if not columns:
        return df
    valid = [c for c in columns if c in df.columns]
    missing = set(columns) - set(valid)
    if missing:
        logger.warning(f"select_columns: columns not found and skipped: {missing}")
    return df[valid]


# ──────────────────────────────────────────────────────────────────────
# 9. format_date
# ──────────────────────────────────────────────────────────────────────

@register_step("format_date")
def format_date(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    format: Optional[str] = None,
    dayfirst: bool = True,
    **params,
) -> pd.DataFrame:
    """Parse string columns into standard datetime format.
    
    Universal Parser: handles mixed separators (. vs -) and attempts 
    multiple international formats if standard inference fails.

    Args:
        df: Input DataFrame.
        columns: List of columns to convert.
        format: Explicit strftime format. If ``None``, uses smart inference.
        dayfirst: Whether to interpret ambiguous dates as DD-MM. Default ``True``.

    Returns:
        DataFrame with formatted datetime columns.
    """
    if not columns:
        return df
    df = df.copy()
    
    # Common formats to attempt if default fails
    fallback_formats = [
        "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", 
        "%d/%m/%Y", "%Y/%m/%d", "%b %d, %Y"
    ]

    for col in columns:
        if col not in df.columns:
            continue
            
        # -- Step 1: Pre-process (Standardize Separators) -------------
        if df[col].dtype == "object":
            # Unify separators to '-'
            df[col] = df[col].astype(str).str.replace(".", "-", regex=False)
            df[col] = df[col].str.replace("/", "-", regex=False)
        
        # -- Step 2: Attempt Conversion ('Accumulative' Strategy) -----
        # This strategy iteratively fills NaTs by trying different formats
        
        # Primary attempt: Let pandas infer
        converted = pd.to_datetime(
            df[col], 
            format=format, 
            dayfirst=dayfirst, 
            errors="coerce"
        )
        
        # Progressive fill: Try fallback formats for remaining NaTs
        for fmt in fallback_formats:
            if not converted.isnull().any():
                break
            
            mask = converted.isnull()
            # Only try to parse the remaining NaTs
            temp_parsed = pd.to_datetime(df[col][mask], format=fmt, errors="coerce")
            
            # Update only the previously null positions with successfully parsed values
            if temp_parsed.notnull().any():
                converted.loc[mask] = temp_parsed
        
        df[col] = converted
        
        # Final Verification: Log a warning if any NaTs exist
        num_nat = converted.isnull().sum()
        if num_nat > 0:
            logger.warning(
                f"format_date: '{col}' has {num_nat} unparseable dates (set to NaT)."
            )
                    
    return df


# ──────────────────────────────────────────────────────────────────────
# 10. outlier_detection
# ──────────────────────────────────────────────────────────────────────

@register_step("outlier_detection")
def outlier_detection(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    method: str = "iqr",
    action: str = "remove",
    threshold: float = 1.5,
    **params,
) -> pd.DataFrame:
    """Detect and handle numerical outliers using IQR or Z-score.

    Args:
        df: Input DataFrame.
        columns: Numeric columns to check.
        method: ``"iqr"`` (default) or ``"zscore"``.
        action: ``"remove"`` row (default) or ``"clip"`` values.
        threshold: Sensitivity. Default ``1.5`` for IQR, ``3.0`` for Z-score.

    Returns:
        DataFrame with outliers handled.
    """
    if not columns:
        return df
    df = df.copy()
    mask = pd.Series(True, index=df.index)

    for col in columns:
        if col not in df.columns or not pd.api.types.is_numeric_dtype(df[col]):
            continue

        if method == "iqr":
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - threshold * iqr
            upper = q3 + threshold * iqr
            if action == "remove":
                mask &= (df[col] >= lower) & (df[col] <= upper)
            else:
                df[col] = df[col].clip(lower, upper)
        elif method == "zscore":
            z = (df[col] - df[col].mean()) / df[col].std()
            if action == "remove":
                mask &= z.abs() <= threshold
            else:
                mean, std = df[col].mean(), df[col].std()
                df[col] = df[col].clip(mean - threshold * std, mean + threshold * std)

    if action == "remove":
        before = len(df)
        df = df[mask]
        logger.debug(f"outlier_detection: dropped {before - len(df):,} rows")
    return df


# ──────────────────────────────────────────────────────────────────────
# 11. encode_categorical
# ──────────────────────────────────────────────────────────────────────

@register_step("encode_categorical")
def encode_categorical(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    method: str = "label",
    **params,
) -> pd.DataFrame:
    """Encode text columns into numerical values.

    Args:
        df: Input DataFrame.
        columns: Columns to encode.
        method: Currently only supports ``"label"``.

    Returns:
        DataFrame with encoded columns.
    """
    if not columns:
        return df
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = df[col].astype("category").cat.codes
    return df


# ──────────────────────────────────────────────────────────────────────
# 12. scale_numeric
# ──────────────────────────────────────────────────────────────────────

@register_step("scale_numeric")
def scale_numeric(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    method: str = "minmax",
    **params,
) -> pd.DataFrame:
    """Scale numeric columns to a specific range.

    Args:
        df: Input DataFrame.
        columns: Columns to scale.
        method: ``"minmax"`` (rescales to 0-1) or ``"standard"`` (zero mean, unit std).

    Returns:
        DataFrame with scaled columns.
    """
    if not columns:
        return df
    df = df.copy()
    for col in columns:
        if col not in df.columns or not pd.api.types.is_numeric_dtype(df[col]):
            continue

        if method == "minmax":
            mi = df[col].min()
            ma = df[col].max()
            if ma > mi:
                df[col] = (df[col] - mi) / (ma - mi)
        elif method == "standard":
            mu = df[col].mean()
            sigma = df[col].std()
            if sigma > 0:
                df[col] = (df[col] - mu) / sigma
    return df


# ──────────────────────────────────────────────────────────────────────
# 13. feature_engine
# ──────────────────────────────────────────────────────────────────────

@register_step("feature_engine")
def feature_engine(
    df: pd.DataFrame,
    output_column: str,
    operation: str,
    columns: List[str],
    **params,
) -> pd.DataFrame:
    """Create a new feature based on an arithmetic operation of other columns.

    Args:
        df: Input DataFrame.
        output_column: Name of the new column to create.
        operation: ``"add"``, ``"sub"``, ``"mul"``, ``"div"``.
        columns: Exactly two column names to use in the operation.

    Returns:
        DataFrame with the new feature column.
    """
    if len(columns) != 2:
        raise ValueError("feature_engine: must provide exactly 2 columns.")
    col1, col2 = columns
    if col1 not in df.columns or col2 not in df.columns:
        return df

    df = df.copy()
    if operation == "add":
        df[output_column] = df[col1] + df[col2]
    elif operation == "sub":
        df[output_column] = df[col1] - df[col2]
    elif operation == "mul":
        df[output_column] = df[col1] * df[col2]
    elif operation == "div":
        df[output_column] = df[col1] / df[col2]
    return df
# ──────────────────────────────────────────────────────────────────────
# 14. clean_text
# ──────────────────────────────────────────────────────────────────────

@register_step("clean_text")
def clean_text(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    lowercase: bool = True,
    remove_extra_whitespace: bool = True,
    **params,
) -> pd.DataFrame:
    """Basic text cleaning for NLP/LLM tasks."""
    if not columns:
        return df
    df = df.copy()
    for col in columns:
        if col not in df.columns or df[col].dtype != "object":
            continue
        series = df[col].astype(str)
        if lowercase:
            series = series.str.lower()
        if remove_extra_whitespace:
            series = series.str.replace(r"\s+", " ", regex=True).str.strip()
        df[col] = series
    return df


# ──────────────────────────────────────────────────────────────────────
# 15. chunk_text
# ──────────────────────────────────────────────────────────────────────

@register_step("chunk_text")
def chunk_text(
    df: pd.DataFrame,
    column: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    **params,
) -> pd.DataFrame:
    """Split long text into smaller overlapping chunks (for RAG)."""
    if column not in df.columns:
        return df
        
    rows = []
    for _, row in df.iterrows():
        text = str(row[column])
        # Simple character-based chunking
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            new_row = row.to_dict()
            new_row[column] = chunk
            new_row["chunk_index"] = start // (chunk_size - chunk_overlap)
            rows.append(new_row)
            if end >= len(text):
                break
            start += (chunk_size - chunk_overlap)
            
    return pd.DataFrame(rows)


# ──────────────────────────────────────────────────────────────────────
# 16. generate_metadata
# ──────────────────────────────────────────────────────────────────────

@register_step("generate_metadata")
def generate_metadata(
    df: pd.DataFrame,
    column: str,
    **params,
) -> pd.DataFrame:
    """Generate basic metadata (length, word count) for a text column."""
    if column not in df.columns:
        return df
    df = df.copy()
    df[f"{column}_length"] = df[column].astype(str).str.len()
    df[f"{column}_word_count"] = df[column].astype(str).str.split().str.len()
    return df

