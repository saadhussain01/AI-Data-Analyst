"""
column_detector.py — Detects column types and suggests smart analyses.
"""

import pandas as pd
import numpy as np


def _detect_column_types(df: pd.DataFrame) -> dict:
    """
    Categorise every column into numeric, datetime, or categorical.
    Returns a dict with three lists.
    """
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    datetime_cols = []
    # Already proper datetime dtype
    for col in df.select_dtypes(include=["datetime64"]).columns:
        datetime_cols.append(col)

    # String columns that look like dates
    import warnings
    for col in df.select_dtypes(include=["object"]).columns:
        if col in datetime_cols:
            continue
        sample = df[col].dropna().head(100)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(sample, errors="coerce")
            if parsed.notna().sum() / max(len(sample), 1) >= 0.8:
                datetime_cols.append(col)
        except Exception:
            pass

    # Categorical: low-cardinality, non-numeric, non-datetime
    categorical_cols = []
    already_typed = set(numeric_cols + datetime_cols)
    for col in df.columns:
        if col in already_typed:
            continue
        n_unique = df[col].nunique()
        if n_unique <= max(20, int(len(df) * 0.05)):
            categorical_cols.append(col)

    return {
        "numeric": numeric_cols,
        "datetime": datetime_cols,
        "categorical": categorical_cols,
    }


def suggest_prompts(df: pd.DataFrame) -> list[str]:
    """
    Return a list of natural-language analysis prompts tailored to the dataset.
    Always includes generic options, plus targeted ones when the data supports them.
    """
    col_types = _detect_column_types(df)
    suggestions = []

    # Always available
    suggestions.append("Summarize the dataset in 5 bullet points")
    suggestions.append("Show summary statistics")

    # Categorical
    for col in col_types["categorical"][:2]:
        suggestions.append(f"Show top 10 counts for {col}")

    # Numeric histograms
    for col in col_types["numeric"][:2]:
        suggestions.append(f"Create histogram of {col}")

    # Scatter for first two numeric pairs
    nums = col_types["numeric"]
    if len(nums) >= 2:
        suggestions.append(f"Compare {nums[0]} vs {nums[1]}")

    # Time series
    if col_types["datetime"] and col_types["numeric"]:
        date_col = col_types["datetime"][0]
        val_col = col_types["numeric"][0]
        suggestions.append(f"Monthly {val_col} trend over {date_col}")

    # Correlation heatmap
    if len(nums) >= 2:
        suggestions.append("Show correlation heatmap")

    # Anomaly detection
    if nums:
        suggestions.append(f"Find anomalies in {nums[0]} using z-score")

    return suggestions
