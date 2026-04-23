# RAILOGIC — SPAD Root Cause Analyzer

An AI-powered Railway SPAD (Signal Passed At Danger) incident analysis tool using a **RAG (Retrieval-Augmented Generation)** pipeline with a local LLM via Ollama.

## Features

- 🔍 **RAG Pipeline** — retrieves relevant sections from indexed railway manuals before generating analysis
- 🤖 **Local LLM** — powered by `gemma3n:e2b` via [Ollama](https://ollama.com/) (no cloud dependency)
- 🖥️ **Web UI** — clean dark-mode interface for both text narratives and log file uploads
- 📄 **Log File Support** — upload `.log`, `.txt`, or `.csv` incident logs for automatic narrative extraction
- 📊 **Structured Output** — returns JSON with root cause category, sub-category, confidence score, and manual reference

## Architecture

```
main.py              ← CLI entry point
app.py               ← Flask web server (UI backend)
ui/index.html        ← Dark-mode web UI
src/
  orchestrator.py    ← RAG pipeline coordinator
  retriever.py       ← Keyword-based context retrieval from knowledge tree
  llm_client.py      ← Ollama API client
  indexer.py         ← PDF manual parser → knowledge_tree.json
  log_parser.py      ← Log file → narrative extractor
Resources/           ← Place your railway manual PDFs here
Knowledge/           ← Generated knowledge tree (auto-created by indexer)
```

## Setup

### 1. Prerequisites

- Python 3.9+
- [Ollama](https://ollama.com/) installed and running
- `gemma3n:e2b` model pulled: `ollama pull gemma3n:e2b`

### 2. Install dependencies

```bash
python -m venv env
source env/bin/activate
pip install -r requirements.txt
```

### 3. Add your railway manuals

Place PDF manuals in the `Resources/` folder, then run the indexer:

```bash
python -c "from src.indexer import index_all; index_all()"
```

### 4. Run

**Web UI (recommended):**
```bash
python app.py
# Open http://127.0.0.1:5000
```

**CLI:**
```bash
python main.py "Train skipped red signal at yard; driver was on overtime."
```

## Usage

### Text Narrative
Type or paste an incident description directly into the UI.

### Log File Upload
Upload a `.log`, `.txt`, or `.csv` file — the system automatically extracts the most SPAD-relevant lines and builds a narrative for analysis.

### Output
```json
{
  "root_cause_category": "Loco Pilot",
  "sub_category": "Fatigue / Overtime",
  "confidence_score": 0.87,
  "source_page": 42
}
```

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Ollama (`gemma3n:e2b`) |
| Retrieval | Keyword-scored knowledge tree |
| Backend | Python + Flask |
| PDF Parsing | PyMuPDF (fitz) |
| Frontend | Vanilla HTML/CSS/JS |
