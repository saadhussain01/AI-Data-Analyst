# 📊 Personal AI Data Analyst

An AI-powered data analysis tool that lets you explore CSV, Excel, and JSON datasets using plain English — no coding required.

## Architecture

```
User Prompt
     │
     ▼
prompt_to_code()  ──▶  Deterministic Python code  ──▶  run_code()  ──▶  Result
     │                  (histograms, stats, etc.)
     │ (no match)
     ▼
ask_llm()  ──▶  LLM-generated Python code  ──▶  run_code()  ──▶  Result
```

The LLM **never answers directly** — it only writes Python. Python does all the maths.

## Quick Start

```bash
# 1. Clone / unzip the project
cd ai_data_analyst

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Set Anthropic key for cloud LLM
export ANTHROPIC_API_KEY=sk-ant-...

# 5. (Optional) Install Ollama for local LLM
#    https://ollama.com  →  then:  ollama pull llama3.1

# 6. Run the app
streamlit run app.py
```

The app opens at **http://localhost:8501**.

## LLM Backends (priority order)

| Backend   | Setup required                            |
|-----------|-------------------------------------------|
| Anthropic | Set `ANTHROPIC_API_KEY` env variable      |
| Ollama    | Install Ollama + `ollama pull llama3.1`   |
| None      | Only built-in rules work (still powerful) |

## Supported Analyses (built-in, no LLM needed)

- Dataset summary (rows, columns, missing values)
- Summary statistics (`describe`)
- Top N value counts for categorical columns
- Histograms for numeric columns
- Scatter plots comparing two numeric columns
- Monthly time-series trend
- Correlation heatmap
- Anomaly detection via z-score

## File Structure

```
ai_data_analyst/
├── app.py                # Streamlit frontend
├── data_loader.py        # CSV / Excel / JSON ingestion
├── column_detector.py    # Auto type detection + prompt suggestions
├── prompt_to_code.py     # Deterministic prompt → Python code
├── execution_engine.py   # Safe exec() wrapper
├── llm_integration.py    # Anthropic / Ollama backends
└── requirements.txt
```
