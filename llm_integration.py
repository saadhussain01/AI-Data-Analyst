"""
llm_integration.py — Optional LLM back-end via Google Gemini (free tier) or Ollama.

Priority:
  1. Google Gemini  (if GEMINI_API_KEY is set)  — free tier: 15 RPM / 1 M TPM
  2. Ollama local model (if ollama CLI is available)
  3. Graceful failure message

Get a free Gemini API key at: https://aistudio.google.com/apikey
"""

import re
import os
import subprocess
import textwrap
import pandas as pd
from dotenv import load_dotenv

load_dotenv()   # load GEMINI_API_KEY from .env if present


# ── shared helpers ─────────────────────────────────────────────────────────────

def _build_system_prompt(df: pd.DataFrame) -> str:
    sample_cols = list(df.columns[:20])
    dtypes_info = "\n".join(f"  {c}: {str(df[c].dtype)}" for c in sample_cols)
    return textwrap.dedent(f"""\
        You are a Python data analysis expert.
        The user has a pandas DataFrame called `df` with these columns and dtypes:
        {dtypes_info}
        Shape: {df.shape[0]:,} rows × {df.shape[1]} columns

        Rules:
        - Return ONLY valid Python code, nothing else.
        - Do NOT include markdown fences (``` or ```python).
        - Use only: pandas (pd), numpy (np), matplotlib.pyplot (plt), scipy.
        - For plots, save to a temp file and set: output_path = <path>; output_type = "image"
        - For DataFrames set: output_df = <df>;  output_type = "dataframe"
        - For text set:       result = <str>;    output_type = "text"
        - The variable `df` already exists — do NOT redefine it.
    """)


def _extract_code(raw: str) -> str:
    """Strip markdown fences if the model adds them anyway."""
    raw = raw.strip()
    raw = re.sub(r"^```(?:python)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```\s*$", "", raw)
    return raw.strip()


# ── Gemini back-end ───────────────────────────────────────────────────────────

def _ask_gemini(
    user_prompt: str,
    df: pd.DataFrame,
    model: str = "gemini-2.5-flash",   # free-tier model
) -> str | None:
    """
    Call the Google Gemini API using the official `google-genai` SDK.
    Returns generated Python code, or None on any failure.

    Free tier limits (as of 2025):
      gemini-2.5-flash  → 15 requests/min, 1 000 000 tokens/min, 200 req/day
    """
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        return None

    try:
        from google import genai                          # type: ignore
        from google.genai import types as genai_types    # type: ignore
    except ImportError:
        print("[LLM] google-genai not installed. Run: pip install google-genai")
        return None

    system = _build_system_prompt(df)
    full_prompt = f"{system}\n\nUser request: {user_prompt}"

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=full_prompt,
            config=genai_types.GenerateContentConfig(
                max_output_tokens=1024,
                temperature=0.1,       # low temp → more deterministic code
            ),
        )
        raw = response.text or ""
        return _extract_code(raw) if raw.strip() else None

    except Exception as exc:
        print(f"[LLM] Gemini error: {exc}")
        return None


# ── Ollama back-end ───────────────────────────────────────────────────────────

def _ask_ollama(
    user_prompt: str,
    df: pd.DataFrame,
    model: str = "llama3.1",
) -> str | None:
    system = _build_system_prompt(df)
    full_prompt = f"{system}\n\nUser request: {user_prompt}"

    try:
        proc = subprocess.run(
            ["ollama", "run", model],
            input=full_prompt,
            capture_output=True,
            text=True,
            timeout=120,
        )
        raw = proc.stdout.strip()
        if not raw:
            return None
        return _extract_code(raw)
    except FileNotFoundError:
        return None                  # ollama not installed
    except subprocess.TimeoutExpired:
        print("[LLM] Ollama timed out after 120 s")
        return None
    except Exception as exc:
        print(f"[LLM] Ollama error: {exc}")
        return None


# ── Public API ────────────────────────────────────────────────────────────────

def ask_llm(
    user_prompt: str,
    df: pd.DataFrame,
    ollama_model: str = "llama3.1",
    gemini_model: str = "gemini-2.5-flash",
) -> str:
    """
    Attempt to generate Python analysis code for *user_prompt*.

    Tries Gemini first (if GEMINI_API_KEY is set), then Ollama, then returns a
    human-readable error string so the UI can display it gracefully.
    """
    code = _ask_gemini(user_prompt, df, model=gemini_model)
    if code:
        return code

    code = _ask_ollama(user_prompt, df, model=ollama_model)
    if code:
        return code

    return (
        "# LLM unavailable\n"
        "result = (\n"
        "    'No LLM backend was found.\\n\\n'\n"
        "    'To enable AI-powered custom queries:\\n'\n"
        "    '  1. Get a FREE Gemini API key at https://aistudio.google.com/apikey\\n'\n"
        "    '  2. Set it in your terminal: export GEMINI_API_KEY=your_key_here\\n'\n"
        "    '  3. Restart the app\\n\\n'\n"
        "    'Alternatively, install Ollama (https://ollama.com) for fully local AI.'\n"
        ")\n"
        "output_type = 'text'\n"
    )
