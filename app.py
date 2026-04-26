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
from flask import Flask, request, jsonify, send_from_directory, session, redirect, url_for

# Ensure src/ is on the path regardless of CWD
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

from src.orchestrator import analyze_spad
from src.log_parser import parse_log_content
from src.llm_client import get_available_models
from src.db import init_db, verify_user, get_all_users, add_user, delete_user

app = Flask(__name__, static_folder="ui", static_url_path="")
app.secret_key = "railogic_super_secret_key"

# Initialize the database and ensure default admin exists
init_db()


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
    if not session.get("user"):
        return redirect(url_for("login_page"))
    return send_from_directory("ui", "index.html")

@app.route("/login")
def login_page():
    if session.get("user"):
        return redirect(url_for("index"))
    return send_from_directory("ui", "login.html")

@app.route("/api/login", methods=["POST"])
def login_api():
    data = request.get_json(force=True, silent=True) or {}
    username = data.get("username")
    password = data.get("password")

    if username and password:
        user_info = verify_user(username, password)
        if user_info:
            session["user"] = user_info["username"]
            session["role"] = user_info["role"]
            return jsonify({"success": True})
            
    return jsonify({"error": "Invalid username or password"}), 401

@app.route("/api/logout", methods=["POST"])
def logout_api():
    session.clear()
    return jsonify({"success": True})

@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    if not session.get("user"):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({
        "username": session.get("user"),
        "role": session.get("role")
    })

# ──────────────────────────────────────────────
# Admin Panel Routes
# ──────────────────────────────────────────────

@app.route("/api/admin/users", methods=["GET"])
def get_users():
    if session.get("role") != "admin":
        return jsonify({"error": "Forbidden"}), 403
    return jsonify({"users": get_all_users()})

@app.route("/api/admin/users", methods=["POST"])
def create_user():
    if session.get("role") != "admin":
        return jsonify({"error": "Forbidden"}), 403
    
    data = request.get_json(force=True, silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    role = data.get("role", "user")
    
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
        
    success, msg = add_user(username, password, role)
    if success:
        return jsonify({"success": True, "message": msg})
    return jsonify({"error": msg}), 400

@app.route("/api/admin/users/<username>", methods=["DELETE"])
def remove_user(username):
    if session.get("role") != "admin":
        return jsonify({"error": "Forbidden"}), 403
        
    success, msg = delete_user(username)
    if success:
        return jsonify({"success": True, "message": msg})
    return jsonify({"error": msg}), 400


@app.route("/api/status")
def status():
    return jsonify({
        "knowledge_tree": _knowledge_tree_exists(),
        "ollama": _ollama_alive(),
    })

@app.route("/api/models")
def models_api():
    if not session.get("user"):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(get_available_models())


@app.route("/api/analyze/text", methods=["POST"])
def analyze_text():
    if not session.get("user"):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(force=True, silent=True) or {}
    narrative = (data.get("narrative") or "").strip()
    provider = data.get("provider", "ollama")
    model_name = data.get("model", "gemma3n:e2b")
    api_key = data.get("api_key")

    if not narrative:
        return jsonify({"error": "narrative field is required"}), 400

    if not _knowledge_tree_exists():
        return jsonify({"error": "Knowledge tree not found. Please run the indexer first."}), 503

    try:
        result = analyze_spad(narrative, provider=provider, model_name=model_name, api_key=api_key)
        if isinstance(result, dict) and "incidents" in result:
            result = result["incidents"]
        if not isinstance(result, list):
            result = [result] if isinstance(result, dict) else []
            
        return jsonify({
            "_meta": {"input_type": "text", "narrative_preview": narrative[:120]},
            "incidents": result
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/analyze/log", methods=["POST"])
def analyze_log():
    if not session.get("user"):
        return jsonify({"error": "Unauthorized"}), 401

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    f = request.files["file"]
    if f.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    provider = request.form.get("provider", "ollama")
    model_name = request.form.get("model", "gemma3n:e2b")
    api_key = request.form.get("api_key")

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

        result = analyze_spad(narrative, provider=provider, model_name=model_name, api_key=api_key)
        if isinstance(result, dict) and "incidents" in result:
            result = result["incidents"]
        if not isinstance(result, list):
            result = [result] if isinstance(result, dict) else []
            
        return jsonify({
            "_meta": {
                "input_type": "log_file",
                "filename": parsed["filename"],
                "line_count": parsed["line_count"],
                "narrative_preview": narrative[:120],
            },
            "incidents": result
        })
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
