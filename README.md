# 📊 Personal AI Data Analyst

> An AI-powered data analysis tool that lets you explore CSV, Excel, and JSON datasets using plain English — no coding required.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-FF4B4B?logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-Free%20Tier-4285F4?logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🧠 Core Philosophy

Most "Chat with Data" tools let the LLM answer analytical questions directly — which leads to hallucinations and wrong calculations on large datasets.

This project takes a different approach:

> **Use AI for reasoning and code generation. Use Python for computation.**

The LLM **never answers directly** — it only writes Python. Python does all the maths.

---

## 🏗️ Architecture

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

### Why this matters

| Approach | Accuracy | Speed | Cost |
|---|---|---|---|
| LLM answers directly | ❌ Hallucinations | ✅ Fast | 💸 High |
| LLM generates code → Python executes | ✅ Exact | ✅ Fast | 💚 Low / Free |

---

## ✨ Features

- 📁 Upload **CSV, Excel (.xlsx/.xls), or JSON** files
- 💬 Ask questions in **plain English** — no SQL, no code
- 📊 Auto-generated **charts** — histograms, scatter plots, heatmaps, time series
- 🔍 **Anomaly detection**, correlation analysis, and summary statistics
- 💡 **Smart prompt suggestions** generated automatically from your dataset structure
- ⚡ **Built-in rule engine** — 8 common analyses run instantly with no LLM call
- 🔑 **Google Gemini** support (free tier — no credit card required)
- 🖥️ **Ollama** support for fully local, offline AI
- 📤 **CSV export** of any result table
- 🕓 **Analysis history** with generated code visible for every result

---

## 🚀 Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/ai-data-analyst.git
cd ai-data-analyst

# 2. Create and activate a virtual environment
python -m venv myenv
myenv\Scripts\activate        # Windows
# source myenv/bin/activate   # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your Gemini API key
# Create a .env file in the project root:
echo GEMINI_API_KEY=your_key_here > .env

# 5. Run the app
streamlit run app.py
```

The app opens at **http://localhost:8501**

> 💡 Get a free Gemini API key at https://aistudio.google.com/apikey — no billing required.

---

## 🔍 check_models.py — Diagnose Your API Key

Before running the app, it is strongly recommended to run this utility script to verify which Gemini models are available on your API key.

```bash
python check_models.py
```

### Why this matters

Not all Gemini models are available on every API key or region. If you see errors like:

```
404 NOT_FOUND: models/gemini-2.0-flash is not found
429 RESOURCE_EXHAUSTED: quota exceeded
```

`check_models.py` tells you exactly which models your key supports, so you can update the model name in `llm_integration.py` or the sidebar without guessing.

### Example output

```
Available models that support generateContent:

  models/gemini-1.5-flash
  models/gemini-1.5-pro
  models/gemini-1.0-pro
```

Copy the model name from this output and use it in the app sidebar or as the default in `llm_integration.py`.

---

## 🤖 LLM Backends

The app tries backends in this priority order:

| Priority | Backend | Setup | Cost |
|---|---|---|---|
| 1st | Google Gemini | Set `GEMINI_API_KEY` in `.env` | Free tier available |
| 2nd | Ollama (local) | Install Ollama + pull a model | Free, fully offline |
| None | Built-in rules | Nothing needed | Always free |

### Setting up Ollama (optional)

```bash
# Install from https://ollama.com, then:
ollama pull llama3.1
```

---

## 📈 Built-in Analyses (no LLM required)

These 8 analyses run instantly via deterministic Python rules:

| Prompt | Output |
|---|---|
| `Summarize the dataset` | Rows, columns, missing values, duplicates |
| `Show summary statistics` | Mean, std, min, max, percentiles |
| `Show top 10 counts for <column>` | Value frequency table |
| `Create histogram of <column>` | Distribution chart |
| `Compare <col1> vs <col2>` | Scatter plot |
| `Monthly <column> trend` | Time-series line chart |
| `Show correlation heatmap` | Numeric correlation matrix |
| `Find anomalies in <column>` | Z-score outlier detection |

Anything beyond these is handled by the LLM.

---

## 📁 File Structure

```
ai_data_analyst/
│
├── app.py                # Streamlit frontend — UI, sidebar, history
├── data_loader.py        # CSV / Excel / JSON ingestion with encoding fallback
├── column_detector.py    # Auto type detection + smart prompt suggestions
├── prompt_to_code.py     # Deterministic prompt → Python code (8 built-in rules)
├── execution_engine.py   # Safe exec() wrapper — returns text / dataframe / image
├── llm_integration.py    # Gemini + Ollama backends with graceful fallback
├── check_models.py       # Utility — lists available Gemini models for your API key
├── requirements.txt      # All dependencies
├── .env                  # Your API keys (never commit this)
└── .gitignore
```

---

## 🛡️ Security Notes

- **Never commit `.env`** — it contains your API key. It is already in `.gitignore`.
- The app uses `exec()` to run generated code. This is intentional and scoped to a controlled namespace with only `pandas`, `numpy`, `matplotlib`, and `scipy`.
- The virtual environment folder (`myenv/`) should also never be committed.

---

## 🔮 Future Improvements

- [ ] Sandboxed code execution (Docker / RestrictedPython)
- [ ] SQL query generation via DuckDB
- [ ] Multi-agent architecture (cleaning, visualisation, stats agents)
- [ ] PDF / PowerPoint report export
- [ ] RAG layer for chatting with documentation
- [ ] Interactive Plotly visualisations

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Data processing | Pandas, NumPy, SciPy |
| Visualisation | Matplotlib |
| LLM (cloud) | Google Gemini (via `google-genai`) |
| LLM (local) | Ollama |
| File formats | openpyxl, xlrd |
| Environment | python-dotenv |

---

## 📄 License

MIT License — free to use, modify, and distribute.
