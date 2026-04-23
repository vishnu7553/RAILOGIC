import sys
import os
from pathlib import Path
from src.orchestrator import analyze_spad

def main():
    # 1. Quick environment check
    knowledge_file = Path("Knowledge/knowledge_tree.json")
    if not knowledge_file.exists():
        print("[!] Error: Knowledge tree not found.")
        print("[*] Please run the indexer first: python -c 'from src.indexer import index_all; index_all()'")
        return

    # 2. Check for input narrative
    if len(sys.argv) < 2:
        print("\nRAILOGIC: SPAD Root Cause Analyzer")
        print("Usage: python main.py \"<incident_narrative>\"")
        print("Example: python main.py \"Train skipped red signal at yard; driver was on overtime.\"\n")
        return

    narrative = sys.argv[1]
    
    print(f"\n[*] Processing Narrative: {narrative}")
    print("[*] Retrieving context and calling gemma3n:e2b...")

    # 3. Run Pipeline
    try:
        result = analyze_spad(narrative)
        
        print("\n" + "="*30)
        print("   ANALYSIS REPORT (JSON)")
        print("="*30)
        
        # Pretty print the JSON output
        import json
        print(json.dumps(result, indent=4))
        print("="*30 + "\n")

    except Exception as e:
        print(f"[!] Critical Error in Pipeline: {e}")

if __name__ == "__main__":
    main()