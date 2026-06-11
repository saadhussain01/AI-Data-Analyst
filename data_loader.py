"""
data_loader.py — Handles loading CSV, Excel, and JSON datasets.
"""

import pandas as pd
import io


def load_data(file_or_path) -> pd.DataFrame:
    """
    Load a dataset from a file path string or a Streamlit UploadedFile object.

    Supports: .csv, .xlsx / .xls, .json

    Returns a pandas DataFrame or raises ValueError for unsupported formats.
    """
    if hasattr(file_or_path, "name"):
        # Streamlit UploadedFile
        name = file_or_path.name.lower()
        raw = file_or_path.read()
        file_or_path.seek(0)          # reset so callers can re-read if needed
        buf = io.BytesIO(raw)
    else:
        # Plain file path string
        name = str(file_or_path).lower()
        buf = file_or_path

    if name.endswith(".csv"):
        # Try common encodings before giving up
        for enc in ("utf-8", "latin-1", "cp1252"):
            try:
                if hasattr(buf, "seek"):
                    buf.seek(0)
                return pd.read_csv(buf, encoding=enc)
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode CSV with common encodings.")

    elif name.endswith((".xlsx", ".xls")):
        return pd.read_excel(buf)

    elif name.endswith(".json"):
        if hasattr(buf, "seek"):
            buf.seek(0)
        try:
            return pd.read_json(buf, orient="records")
        except ValueError:
            if hasattr(buf, "seek"):
                buf.seek(0)
            return pd.read_json(buf)

    else:
        ext = name.rsplit(".", 1)[-1] if "." in name else "unknown"
        raise ValueError(
            f"Unsupported file format '.{ext}'. Please upload CSV, Excel, or JSON."
        )
