"""
log_parser.py — Extracts a coherent incident narrative from log files.

Supports:
  - Plain-text log files (.log, .txt)
  - CSV-like structured logs
  - Timestamped event logs
"""

import re
from pathlib import Path


# Keywords that signal SPAD-relevant events
SPAD_KEYWORDS = [
    "signal", "spad", "passed", "red", "danger", "overshoot", "overrun",
    "driver", "loco", "pilot", "brake", "speed", "warning", "alert",
    "automatic", "atp", "vigilance", "aws", "tpws", "tpe",
    "delay", "overtime", "fatigue", "error", "fault", "failure",
    "emergency", "stop", "proceed", "caution", "restrict",
]


def _score_line(line: str) -> int:
    """Returns a relevance score for a log line based on SPAD keywords."""
    low = line.lower()
    return sum(1 for kw in SPAD_KEYWORDS if kw in low)


def _strip_timestamp(line: str) -> str:
    """Removes common timestamp prefixes from a log line."""
    # Matches: [2024-01-15 08:32:11], 2024-01-15T08:32:11, 08:32:11, etc.
    line = re.sub(
        r"^\[?\d{4}[-/]\d{2}[-/]\d{2}[T ]?\d{2}:\d{2}(:\d{2})?\]?\s*", "", line
    )
    # Matches: [INFO], [ERROR], [WARN], [DEBUG]
    line = re.sub(r"^\[(INFO|WARN|ERROR|DEBUG|CRITICAL)\]\s*", "", line, flags=re.I)
    return line.strip()


def _is_csv(content: str) -> bool:
    """Heuristic: first line has commas and looks like a header."""
    first_line = content.strip().split("\n")[0]
    return first_line.count(",") >= 2


def _parse_csv_log(content: str) -> str:
    """Flattens CSV rows into narrative sentences."""
    lines = content.strip().split("\n")
    if not lines:
        return ""

    headers = [h.strip().strip('"') for h in lines[0].split(",")]
    sentences = []

    for row_line in lines[1:]:
        if not row_line.strip():
            continue
        values = [v.strip().strip('"') for v in row_line.split(",")]
        pairs = [
            f"{h}: {v}" for h, v in zip(headers, values) if v and h
        ]
        if pairs:
            sentences.append("; ".join(pairs))

    return ". ".join(sentences)


def _parse_text_log(content: str) -> str:
    """
    Extracts the most relevant lines from an unstructured log,
    then assembles them into a single narrative paragraph.
    """
    lines = content.split("\n")
    scored = []

    for line in lines:
        line = line.strip()
        if not line or len(line) < 10:
            continue
        clean = _strip_timestamp(line)
        score = _score_line(clean)
        if score > 0 or len(scored) == 0:
            scored.append((score, clean))

    if not scored:
        # Fallback: take first 20 non-empty lines as narrative
        fallback = [l.strip() for l in lines if l.strip()][:20]
        return " ".join(fallback)

    # Sort by relevance, take top-100, then re-sort by original order
    top_lines = sorted(scored, key=lambda x: x[0], reverse=True)[:100]
    # De-duplicate
    seen = set()
    narrative_lines = []
    for _, text in top_lines:
        if text not in seen:
            seen.add(text)
            narrative_lines.append(text)

    return " ".join(narrative_lines)


def parse_log_file(file_path: str) -> dict:
    """
    Public interface: reads a log file and returns a dict with:
      - 'narrative': str  — the extracted narrative for the LLM
      - 'line_count': int — total lines in file
      - 'filename': str   — original filename
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Log file not found: {file_path}")

    content = path.read_text(encoding="utf-8", errors="replace")
    line_count = len(content.splitlines())

    if _is_csv(content):
        narrative = _parse_csv_log(content)
    else:
        narrative = _parse_text_log(content)

    return {
        "narrative": narrative,
        "line_count": line_count,
        "filename": path.name,
    }


def parse_log_content(content: str, filename: str = "uploaded_log") -> dict:
    """
    Same as parse_log_file but works directly on file content string.
    Used when the file is uploaded via HTTP.
    """
    line_count = len(content.splitlines())

    if _is_csv(content):
        narrative = _parse_csv_log(content)
    else:
        narrative = _parse_text_log(content)

    return {
        "narrative": narrative,
        "line_count": line_count,
        "filename": filename,
    }
