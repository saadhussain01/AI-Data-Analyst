"""
prompt_to_code.py — Translates recognised natural-language prompts into
deterministic, safe Python code strings.

Returns a code string when the prompt is recognised, or None to trigger the
LLM fallback path.
"""

import re
import pandas as pd
import numpy as np
from column_detector import _detect_column_types


# ── helpers ──────────────────────────────────────────────────────────────────

def _normalise(text: str) -> str:
    return text.lower().strip()


def _find_col(prompt_lower: str, candidates: list[str]) -> str | None:
    """Return the first candidate column whose name appears in the prompt."""
    for col in candidates:
        if col.lower() in prompt_lower:
            return col
    return None


# ── rule registry ─────────────────────────────────────────────────────────────

def prompt_to_code(prompt: str, df: pd.DataFrame) -> str | None:
    """
    Map a prompt to deterministic Python code.
    The generated code uses: df, pd, np, plt, scipy (already in exec scope).
    Returns None if no rule matches.
    """
    p = _normalise(prompt)
    col_types = _detect_column_types(df)
    nums = col_types["numeric"]
    cats = col_types["categorical"]
    dts  = col_types["datetime"]

    # ── 1. Dataset summary ────────────────────────────────────────────────
    if "summarize" in p or "summary" in p and "statistic" not in p:
        return """
missing = df.isnull().sum().sum()
result = (
    f"Rows       : {len(df):,}\\n"
    f"Columns    : {len(df.columns)}\\n"
    f"Missing    : {missing:,} values ({missing / df.size * 100:.1f} %)\\n"
    f"Numeric    : {len(df.select_dtypes(include='number').columns)} columns\\n"
    f"Categorical: {len(df.select_dtypes(include='object').columns)} columns\\n"
    f"Duplicate rows: {df.duplicated().sum():,}"
)
output_type = "text"
"""

    # ── 2. Summary statistics ────────────────────────────────────────────
    if "summary statistic" in p or "describe" in p:
        return """
output_df = df.describe(include='all').T
output_type = "dataframe"
"""

    # ── 3. Top N counts for a categorical column ─────────────────────────
    m = re.search(r"top\s*(\d+)\s*counts?\s+for\s+(.+)", p)
    if m:
        n   = int(m.group(1))
        raw = m.group(2).strip().rstrip(".")
        col = _find_col(raw, cats) or _find_col(raw, list(df.columns))
        if col:
            return f"""
output_df = df[{col!r}].value_counts().head({n}).reset_index()
output_df.columns = [{col!r}, "Count"]
output_type = "dataframe"
"""

    # ── 4. Histogram ─────────────────────────────────────────────────────
    if "histogram" in p:
        col = _find_col(p, nums)
        if col:
            return f"""
import matplotlib.pyplot as plt, tempfile, os
fig, ax = plt.subplots(figsize=(8, 4))
ax.hist(df[{col!r}].dropna(), bins=30, color="#4F8EF7", edgecolor="white", alpha=0.85)
ax.set_title("Distribution of {col}", fontsize=14, fontweight="bold")
ax.set_xlabel({col!r})
ax.set_ylabel("Frequency")
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
_tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
plt.savefig(_tmp.name, dpi=150)
plt.close()
output_path = _tmp.name
output_type = "image"
"""

    # ── 5. Scatter / compare two numeric columns ──────────────────────────
    if ("compare" in p or "scatter" in p or " vs " in p):
        # Try to extract two columns from the prompt
        found = [c for c in nums if c.lower() in p]
        if len(found) >= 2:
            cx, cy = found[0], found[1]
            return f"""
import matplotlib.pyplot as plt, tempfile
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(df[{cx!r}].dropna(), df[{cy!r}].dropna(),
           alpha=0.5, color="#4F8EF7", edgecolors="none", s=20)
ax.set_xlabel({cx!r})
ax.set_ylabel({cy!r})
ax.set_title(f"Scatter: {cx} vs {cy}", fontsize=14, fontweight="bold")
ax.grid(alpha=0.3)
plt.tight_layout()
_tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
plt.savefig(_tmp.name, dpi=150)
plt.close()
output_path = _tmp.name
output_type = "image"
"""
        elif len(found) == 1 and len(nums) >= 2:
            cx = found[0]
            cy = [c for c in nums if c != cx][0]
            return f"""
import matplotlib.pyplot as plt, tempfile
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(df[{cx!r}].dropna(), df[{cy!r}].dropna(),
           alpha=0.5, color="#4F8EF7", edgecolors="none", s=20)
ax.set_xlabel({cx!r})
ax.set_ylabel({cy!r})
ax.set_title(f"Scatter: {cx} vs {cy}", fontsize=14, fontweight="bold")
ax.grid(alpha=0.3)
plt.tight_layout()
_tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
plt.savefig(_tmp.name, dpi=150)
plt.close()
output_path = _tmp.name
output_type = "image"
"""

    # ── 6. Top N rows by a numeric column ─────────────────────────────────
    m = re.search(r"top\s*(\d+)\s+(?:rows?\s+)?(?:by\s+)?(.+)", p)
    if m and "counts" not in m.group(0):
        n   = int(m.group(1))
        raw = m.group(2).strip().rstrip(".")
        col = _find_col(raw, nums)
        if col:
            return f"""
output_df = df.nlargest({n}, {col!r})
output_type = "dataframe"
"""

    # ── 7. Monthly trend / time-series ────────────────────────────────────
    if "monthly" in p or "trend" in p or "time" in p:
        if dts and nums:
            date_col = _find_col(p, dts) or dts[0]
            val_col  = _find_col(p, nums) or nums[0]
            return f"""
import matplotlib.pyplot as plt, tempfile
_ts = df.copy()
_ts[{date_col!r}] = pd.to_datetime(_ts[{date_col!r}], errors="coerce")
_ts = _ts.dropna(subset=[{date_col!r}])
_monthly = _ts.set_index({date_col!r})[{val_col!r}].resample("ME").sum()
fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(_monthly.index, _monthly.values, marker="o", color="#4F8EF7", linewidth=2)
ax.fill_between(_monthly.index, _monthly.values, alpha=0.15, color="#4F8EF7")
ax.set_title("Monthly {val_col} Trend", fontsize=14, fontweight="bold")
ax.set_xlabel("Month")
ax.set_ylabel({val_col!r})
ax.grid(alpha=0.3)
plt.tight_layout()
_tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
plt.savefig(_tmp.name, dpi=150)
plt.close()
output_path = _tmp.name
output_type = "image"
"""

    # ── 8. Correlation heatmap ────────────────────────────────────────────
    if "correlation" in p or "heatmap" in p or "corr" in p:
        if len(nums) >= 2:
            return """
import matplotlib.pyplot as plt, tempfile
_corr = df[{cols}].corr()
fig, ax = plt.subplots(figsize=(max(6, len(_corr)//2 + 4), max(5, len(_corr)//2 + 3)))
im = ax.imshow(_corr, cmap="RdYlBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(_corr.columns)))
ax.set_yticks(range(len(_corr.columns)))
ax.set_xticklabels(_corr.columns, rotation=45, ha="right", fontsize=9)
ax.set_yticklabels(_corr.columns, fontsize=9)
for i in range(len(_corr)):
    for j in range(len(_corr.columns)):
        ax.text(j, i, f"{{_corr.iloc[i, j]:.2f}}", ha="center", va="center",
                fontsize=8, color="black")
plt.colorbar(im, ax=ax)
ax.set_title("Correlation Heatmap", fontsize=14, fontweight="bold")
plt.tight_layout()
_tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
plt.savefig(_tmp.name, dpi=150)
plt.close()
output_path = _tmp.name
output_type = "image"
""".replace("{cols}", repr(nums))

    # ── 9. Anomaly detection via z-score ──────────────────────────────────
    if "anomal" in p or "z-score" in p or "outlier" in p:
        col = _find_col(p, nums) or (nums[0] if nums else None)
        if col:
            return f"""
from scipy import stats as _stats
_z = np.abs(_stats.zscore(df[{col!r}].dropna()))
_idx = df[{col!r}].dropna().index[_z > 3]
output_df = df.loc[_idx].copy()
output_df["z_score"] = _z[_z > 3]
output_df = output_df.sort_values("z_score", ascending=False)
if len(output_df) == 0:
    result = f"No anomalies found in '{col}' (z-score threshold = 3)."
    output_type = "text"
else:
    output_type = "dataframe"
"""

    # No rule matched — caller should try LLM path
    return None
