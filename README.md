# RAILOGIC — SPAD Root Cause Analyzer

An AI-powered Railway SPAD (Signal Passed At Danger) incident analysis tool utilizing a **Retrieval-Augmented Generation (RAG)** pipeline. RAILOGIC processes complex textual narratives and raw log files, retrieves relevant railway operating procedures from a custom knowledge base, and outputs highly structured, multi-incident JSON reports. The pipeline spans a Flask API gateway, a PDF indexing and retrieval layer, and a provider-agnostic LLM layer, all coordinated through a single orchestrator.

## Key Features

- **Multi-Provider AI Routing**: Support for local privacy-first models (via Ollama) as well as cloud-based intelligence (OpenAI ChatGPT, Google Gemini) via a dynamic routing architecture.
- **Local RAG Pipeline**: Ingests custom PDF railway manuals and automatically retrieves the exact pages and operating rules relevant to the analyzed incident.
- **Advanced Log Parsing**: Capable of processing raw `.log`, `.txt`, or `.csv` files. The system implements intelligent chunking to extract multiple independent incidents from a single complex file.
- **Secure User Management**: Features a built-in SQLite database utilizing PBKDF2 SHA-256 cryptographic password hashing.
- **Admin Dashboard**: Role-based access control (RBAC) panel embedded within the user interface for streamlined employee account management.
- **Modern UI Architecture**: A responsive dark/light mode interface built with vanilla CSS, implementing scalable vector graphics (SVG) and optimized micro-interactions.

---

## Architecture

![RAILOGIC Architecture](Picture1.png)

The system is organized around the components shown above; the repository layout below maps directly to them:

```text
RAILOGIC/
├── app.py               # Flask web server & API Gateway
├── Makefile             # Automation scripts
├── users.db             # SQLite database (auto-generated)
├── src/
│   ├── orchestrator.py  # RAG pipeline coordinator & JSON formatter
│   ├── retriever.py     # Keyword-based context retrieval
│   ├── llm_client.py    # Multi-provider (Ollama/OpenAI/Gemini) router
│   ├── log_parser.py    # Log file text chunking
│   ├── indexer.py       # PDF manual parser -> knowledge tree
│   └── db.py            # SQLite user authentication & RBAC logic
├── ui/
│   ├── index.html       # Main application dashboard
│   └── login.html       # Authentication screen
├── Resources/           # Target directory for PDF manuals
└── Knowledge/           # Generated knowledge tree output
```

---

## Setup & Installation

A `Makefile` is provided to fully automate the installation process.

### 1. Prerequisites
- Python 3.9+
- *(Optional)* [Ollama](https://ollama.com/) installed and running locally for offline inference.

### 2. Automatic Setup
Execute the following command to automatically create a virtual environment (`env/`) and install all required dependencies:
```bash
make setup
```

### 3. Build the Knowledge Base
Place any required operating manual PDFs into the `Resources/` directory, then execute the indexer to build the custom RAG knowledge tree:
```bash
make index
```

### 4. Start the Server
```bash
make run
```
The application will start on `http://127.0.0.1:5000`.

---

## Authentication & Access Control

RAILOGIC is protected by a secure, session-based authentication system.

**Initial Provisioning:**
If the database is empty upon the first launch, the system automatically provisions a master administrator account to prevent lockout:
- **Username:** `admin`
- **Password:** `admin`

**Managing Users:**
Log in with the administrator account to access the **Admin Panel**. From this interface, administrators can securely provision new user accounts and assign standard `user` or elevated `admin` privileges.

---

## Application Usage

### 1. Model Configuration
Utilize the Model Configuration panel to select the desired LLM provider.
- When selecting **Ollama**, the system will automatically query and list all locally installed models.
- When selecting **OpenAI** or **Gemini**, input the respective API key. Keys are securely stored in the local browser session.

### 2. Analysis Modes
- **Narrative Text**: Input a manual description directly into the text field.
- **Log File Upload**: Upload server logs or telemetry data. The system will filter extraneous noise and identify discrete incidents.

### 3. Output Format
RAILOGIC outputs distinct Incident records detailing:
- **Root Cause Category** (e.g., Loco Pilot, Equipment, Signal)
- **Sub-Category**
- **Confidence Score**
- **Source Reference** (exact page reference from the ingested PDF manuals)
- An expandable view of the raw JSON response for debugging and integration.

---

## Maintenance

To cleanly remove Python compilation artifacts (`__pycache__` and `.pyc` files), execute:
```bash
make clean
```
*(Note: This command does not modify the `users.db` database or the `env/` virtual environment).*
