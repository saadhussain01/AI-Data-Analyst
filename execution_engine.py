"""
execution_engine.py — Safely executes generated Python code against a DataFrame.

Supported output types the code may produce:
  text        → set result = "some string"   and  output_type = "text"
  dataframe   → set output_df = <DataFrame>  and  output_type = "dataframe"
  image       → set output_path = <PNG path> and  output_type = "image"
"""

import traceback
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")          # non-interactive backend – safe in threads
import matplotlib.pyplot as plt

try:
    from scipy import stats as _scipy_stats   # optional but common
except ImportError:
    _scipy_stats = None


def run_code(df: pd.DataFrame, code: str) -> dict:
    """
    Execute *code* in a controlled namespace that includes df, pd, np, plt,
    and scipy.stats.  Returns a dict:

        {"type": "text",      "value": str}
        {"type": "dataframe", "value": pd.DataFrame}
        {"type": "image",     "value": str}   ← path to saved PNG
        {"type": "error",     "value": str}   ← error message
    """
    namespace = {
        "df":        df,
        "pd":        pd,
        "np":        np,
        "plt":       plt,
        "scipy":     None,          # placeholder; real import is in the code
        # pre-initialise output sentinels so generated code can safely omit them
        "output_type":  None,
        "result":       None,
        "output_df":    None,
        "output_path":  None,
    }
    if _scipy_stats is not None:
        import scipy
        namespace["scipy"] = scipy

    try:
        exec(compile(code, "<generated>", "exec"), namespace)   # noqa: S102
    except Exception:
        return {
            "type":  "error",
            "value": f"Execution error:\n{traceback.format_exc()}",
        }

    otype = namespace.get("output_type")

    if otype == "text" and namespace.get("result") is not None:
        return {"type": "text", "value": str(namespace["result"])}

    if otype == "dataframe" and namespace.get("output_df") is not None:
        val = namespace["output_df"]
        if not isinstance(val, pd.DataFrame):
            val = pd.DataFrame(val)
        return {"type": "dataframe", "value": val}

    if otype == "image" and namespace.get("output_path") is not None:
        return {"type": "image", "value": namespace["output_path"]}

    # ── Fallback: try to infer output from what was set ───────────────────
    if namespace.get("output_df") is not None:
        val = namespace["output_df"]
        if not isinstance(val, pd.DataFrame):
            val = pd.DataFrame(val)
        return {"type": "dataframe", "value": val}

    if namespace.get("output_path") is not None:
        return {"type": "image", "value": namespace["output_path"]}

    if namespace.get("result") is not None:
        return {"type": "text", "value": str(namespace["result"])}

    # Nothing useful was produced
    return {
        "type":  "text",
        "value": "Analysis complete — no output was produced by the generated code.",
    }
