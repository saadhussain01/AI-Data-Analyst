"""
app.py — Personal AI Data Analyst  (Streamlit frontend)

Run with:
    streamlit run app.py
"""

import os
import io

import textwrap
import pandas as pd
import streamlit as st

from data_loader       import load_data
from column_detector   import suggest_prompts, _detect_column_types
from prompt_to_code    import prompt_to_code
from execution_engine  import run_code
from llm_integration   import ask_llm

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Data Analyst",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
        /* ── global tweaks ── */
        [data-testid="stAppViewContainer"] { background: #0f1117; }
        [data-testid="stSidebar"]           { background: #161b27; border-right: 1px solid #2a3040; }
        h1, h2, h3 { font-family: 'Inter', sans-serif; }

        /* ── upload area ── */
        [data-testid="stFileUploader"] label { font-size: 0.9rem; color: #a0aec0; }

        /* ── result cards ── */
        .result-card {
            background: #1a2030;
            border: 1px solid #2a3a50;
            border-radius: 10px;
            padding: 1.2rem 1.6rem;
            margin-top: 1rem;
        }

        /* ── subtle tag badges ── */
        .badge {
            display: inline-block;
            background: #1e3a5f;
            color: #63b3ed;
            border-radius: 20px;
            padding: 2px 10px;
            font-size: 0.75rem;
            margin-right: 4px;
        }

        /* ── suggestion buttons ── */
        div[data-testid="stButton"] > button {
            background: #1a2535;
            color: #cbd5e0;
            border: 1px solid #2d3d54;
            border-radius: 8px;
            font-size: 0.82rem;
            text-align: left;
            width: 100%;
            transition: background 0.15s;
        }
        div[data-testid="stButton"] > button:hover {
            background: #1e3a5f;
            border-color: #4299e1;
            color: #e2e8f0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Session state ──────────────────────────────────────────────────────────────
if "df"              not in st.session_state: st.session_state.df = None
if "history"         not in st.session_state: st.session_state.history = []
if "custom_prompt"   not in st.session_state: st.session_state.custom_prompt = ""


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 📊 AI Data Analyst")
    st.markdown("Upload a dataset and explore it with natural language.")
    st.divider()

    uploaded = st.file_uploader(
        "Upload your dataset",
        type=["csv", "xlsx", "xls", "json"],
        help="Supported formats: CSV, Excel (.xlsx/.xls), JSON",
    )

    if uploaded is not None:
        try:
            df = load_data(uploaded)
            st.session_state.df = df
            st.session_state.history = []   # fresh history on new upload
            st.success(f"✅  {uploaded.name}  ({df.shape[0]:,} rows × {df.shape[1]} cols)")
        except Exception as e:
            st.error(f"Failed to load file: {e}")

    st.divider()
    st.markdown("### ⚙️ Settings")
    llm_enabled = st.toggle("Enable LLM fallback", value=True,
                            help="Use LLM for prompts that can't be handled by built-in rules.")
    if llm_enabled:
        gemini_key_input = st.text_input(
            "Gemini API Key",
            value=os.environ.get("GEMINI_API_KEY", ""),
            type="password",
            help="Free key at https://aistudio.google.com/apikey",
        )
        if gemini_key_input:
            os.environ["GEMINI_API_KEY"] = gemini_key_input

        gemini_model = st.selectbox(
            "Gemini model",
            ["gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
            help="gemini-2.5-flash is recommended — fastest & free.",
        )
        ollama_model = st.text_input(
            "Ollama fallback model",
            value="llama3.1",
            help="Used only if Gemini key is not set.",
        )
    else:
        gemini_model = "gemini-2.5-flash"
        ollama_model = "llama3.1"

    st.divider()
    st.markdown(
        "<small style='color:#4a5568'>Built with Streamlit · Pandas · Matplotlib<br>"
        "LLM via Anthropic or Ollama</small>",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# MAIN AREA
# ══════════════════════════════════════════════════════════════════════════════

df: pd.DataFrame | None = st.session_state.df

# ── No file yet ───────────────────────────────────────────────────────────────
if df is None:
    st.markdown("# 📊 Personal AI Data Analyst")
    st.markdown(
        "Upload a **CSV**, **Excel**, or **JSON** file in the sidebar to get started. "
        "Once loaded, you can explore your data using natural language — no code required."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("🔍 **Instant Summaries**\nGet row counts, missing values, and data types in seconds.")
    with col2:
        st.info("📈 **Auto Visualisations**\nHistograms, scatter plots, heatmaps — all one click away.")
    with col3:
        st.info("🤖 **AI-Powered Queries**\nAsk anything — the AI generates and runs the Python for you.")
    st.stop()


# ── Dataset loaded ─────────────────────────────────────────────────────────────
st.markdown("## 📋 Dataset Preview")
st.dataframe(df.head(20), width="stretch", height=280)

col_types  = _detect_column_types(df)
suggestions = suggest_prompts(df)

# ── Column badges ──────────────────────────────────────────────────────────────
def _badges(cols, colour):
    return " ".join(
        f'<span class="badge" style="background:#1a2530;color:{colour}">{c}</span>'
        for c in cols[:10]
    )

st.markdown(
    "**Numeric:** " + _badges(col_types["numeric"], "#68d391") + "  "
    "**Datetime:** " + _badges(col_types["datetime"], "#f6ad55") + "  "
    "**Categorical:** " + _badges(col_types["categorical"], "#b794f4"),
    unsafe_allow_html=True,
)

st.divider()

# ── Prompt input ───────────────────────────────────────────────────────────────
st.markdown("## 🔎 Analyse Your Data")

st.markdown("### 💡 Suggested Analyses")
COLS = 3
rows = [suggestions[i:i+COLS] for i in range(0, len(suggestions), COLS)]
for row in rows:
    btn_cols = st.columns(COLS)
    for idx, sug in enumerate(row):
        with btn_cols[idx]:
            if st.button(sug, key=f"sug_{sug}"):
                st.session_state.custom_prompt = sug

st.markdown("### ✏️ Or write your own question")
custom_prompt = st.text_area(
    "Your question",
    value=st.session_state.custom_prompt,
    height=80,
    placeholder="e.g. Show a 7-day rolling average of Sales",
    label_visibility="collapsed",
)

run_col, clear_col, export_col = st.columns([2, 1, 1])
with run_col:
    run_clicked = st.button("▶  Run Analysis", type="primary", width="stretch")
with clear_col:
    if st.button("🗑  Clear History", width="stretch"):
        st.session_state.history = []
        st.rerun()
with export_col:
    # Export last dataframe result if available
    last_df_result = next(
        (h["result"] for h in reversed(st.session_state.history)
         if h.get("result_type") == "dataframe"),
        None,
    )
    if last_df_result is not None:
        csv_buf = io.StringIO()
        last_df_result.to_csv(csv_buf, index=False)
        st.download_button(
            "⬇  Export CSV",
            data=csv_buf.getvalue(),
            file_name="analysis_result.csv",
            mime="text/csv",
            width="stretch",
        )


# ── Execute ────────────────────────────────────────────────────────────────────
if run_clicked and custom_prompt.strip():
    prompt = custom_prompt.strip()

    with st.spinner("Analysing…"):
        code = prompt_to_code(prompt, df)
        source = "rule"

        if code is None:
            if llm_enabled:
                code = ask_llm(prompt, df, ollama_model=ollama_model, gemini_model=gemini_model)
                source = "llm"
            else:
                code = (
                    "result = 'LLM is disabled. Enable it in the sidebar to handle custom queries.'\n"
                    "output_type = 'text'\n"
                )
                source = "none"

        outcome = run_code(df, code)

    # Store in history
    st.session_state.history.append({
        "prompt":      prompt,
        "source":      source,
        "code":        code,
        "result_type": outcome["type"],
        "result":      outcome["value"] if outcome["type"] == "dataframe" else None,
        "outcome":     outcome,
    })

    # Keep history bounded
    if len(st.session_state.history) > 20:
        st.session_state.history = st.session_state.history[-20:]

    st.session_state.custom_prompt = ""


# ── History display ────────────────────────────────────────────────────────────
if st.session_state.history:
    st.divider()
    st.markdown("## 📜 Analysis History")

    for i, entry in enumerate(reversed(st.session_state.history)):
        idx = len(st.session_state.history) - i
        source_label = {"rule": "⚡ built-in rule", "llm": "🤖 LLM", "none": "ℹ️"}.get(entry["source"], "")

        with st.expander(f"#{idx}  {entry['prompt'][:80]}   `{source_label}`", expanded=(i == 0)):
            outcome = entry["outcome"]

            if outcome["type"] == "error":
                st.error(outcome["value"])

            elif outcome["type"] == "text":
                st.markdown(
                    f'<div class="result-card"><pre style="color:#e2e8f0;background:none;margin:0">'
                    f'{outcome["value"]}</pre></div>',
                    unsafe_allow_html=True,
                )

            elif outcome["type"] == "dataframe":
                st.dataframe(outcome["value"], width="stretch")

            elif outcome["type"] == "image":
                st.image(outcome["value"], width="stretch")

            # Show generated code in collapsed section
            with st.expander("🔬 View generated code", expanded=False):
                st.code(entry["code"], language="python")
