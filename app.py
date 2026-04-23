"""
app.py — Flask web server for RAILOGIC UI

Endpoints:
  GET  /                    → serves the UI
  POST /api/analyze/text    → analyze a raw narrative string
  POST /api/analyze/log     → analyze an uploaded log file
  GET  /api/status          → check knowledge tree & Ollama status
"""

import json
import sys
import os
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory

# Ensure src/ is on the path regardless of CWD
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

from src.orchestrator import analyze_spad
from src.log_parser import parse_log_content

app = Flask(__name__, static_folder="ui", static_url_path="")


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _knowledge_tree_exists() -> bool:
    return (BASE_DIR / "Knowledge" / "knowledge_tree.json").exists()


def _ollama_alive() -> bool:
    import requests as req
    try:
        r = req.get("http://localhost:11434/api/tags", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


# ──────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("ui", "index.html")


@app.route("/api/status")
def status():
    return jsonify({
        "knowledge_tree": _knowledge_tree_exists(),
        "ollama": _ollama_alive(),
    })


@app.route("/api/analyze/text", methods=["POST"])
def analyze_text():
    data = request.get_json(force=True, silent=True) or {}
    narrative = (data.get("narrative") or "").strip()

    if not narrative:
        return jsonify({"error": "narrative field is required"}), 400

    if not _knowledge_tree_exists():
        return jsonify({"error": "Knowledge tree not found. Please run the indexer first."}), 503

    try:
        result = analyze_spad(narrative)
        result["_meta"] = {"input_type": "text", "narrative_preview": narrative[:120]}
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/analyze/log", methods=["POST"])
def analyze_log():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    f = request.files["file"]
    if f.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    # Accept .log, .txt, .csv
    allowed = {".log", ".txt", ".csv"}
    ext = Path(f.filename).suffix.lower()
    if ext not in allowed:
        return jsonify({"error": f"Unsupported file type '{ext}'. Use .log, .txt or .csv"}), 400

    content = f.read().decode("utf-8", errors="replace")

    if not content.strip():
        return jsonify({"error": "Uploaded file is empty"}), 400

    if not _knowledge_tree_exists():
        return jsonify({"error": "Knowledge tree not found. Please run the indexer first."}), 503

    try:
        parsed = parse_log_content(content, filename=f.filename)
        narrative = parsed["narrative"]

        if not narrative.strip():
            return jsonify({"error": "Could not extract any narrative from the log file."}), 422

        result = analyze_spad(narrative)
        result["_meta"] = {
            "input_type": "log_file",
            "filename": parsed["filename"],
            "line_count": parsed["line_count"],
            "narrative_preview": narrative[:120],
        }
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("\n╔══════════════════════════════════╗")
    print("║   RAILOGIC  —  Web UI Server     ║")
    print("╚══════════════════════════════════╝")
    print(f"  Knowledge tree : {'✓ Found' if _knowledge_tree_exists() else '✗ Missing (run indexer)'}")
    print(f"  Ollama         : {'✓ Online' if _ollama_alive() else '✗ Offline'}")
    print("  Open: http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)
