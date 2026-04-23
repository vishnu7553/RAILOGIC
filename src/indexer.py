import fitz  # PyMuPDF
import json
import re
from pathlib import Path

def is_heading(line):
    """
    Analyzes a line of text to determine if it's a heading.
    Returns: Heading Level (1, 2, or 3) or None.
    """
    line = line.strip()
    if not line or len(line) < 4:
        return None

    # Level 1: CHAPTER 1, SECTION 2, ANNEXURE A
    if re.match(r'^(CHAPTER|SECTION|ANNEXURE|PART)\s+\d+', line, re.I):
        return 1
    
    # Level 2: Numbered sections like 1.1, 10.2.1
    if re.match(r'^\d+(\.\d+)+', line):
        return 2
    
    # Level 3: Short uppercase lines (likely a sub-header)
    if line.isupper() and len(line) < 60:
        return 3
        
    return None

def build_tree_from_pdf(pdf_path):
    """Parses PDF and organizes content into a hierarchical list."""
    doc = fitz.open(pdf_path)
    nodes = []
    
    print(f"  [>] Extracting text from {pdf_path.name}...")

    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        lines = text.split('\n')
        
        for line in lines:
            level = is_heading(line)
            if level:
                nodes.append({
                    "title": line.strip(),
                    "page": page_num,
                    "level": level,
                    "content": "",
                    "children": []
                })
            elif nodes:
                # Append text to the last found heading
                nodes[-1]["content"] += line.strip() + " "

    doc.close()

    # Convert the flat list of nodes into a nested tree structure
    root = []
    stack = []
    
    for node in nodes:
        # Move up the stack to find the correct parent level
        while stack and stack[-1]["level"] >= node["level"]:
            stack.pop()
            
        if stack:
            stack[-1]["children"].append(node)
        else:
            root.append(node)
            
        stack.append(node)
    
    return root

def index_all():
    """Main function to scan Resources/ and generate Knowledge/knowledge_tree.json"""
    resources_dir = Path("Resources")
    output_dir = Path("Knowledge")
    output_file = output_dir / "knowledge_tree.json"

    # Create directories if they don't exist
    resources_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)

    all_docs = []
    pdf_files = list(resources_dir.glob("*.pdf"))

    if not pdf_files:
        print("[!] No PDFs found in 'Resources/' folder. Please add your manuals.")
        return

    for pdf_path in pdf_files:
        print(f"[*] Processing: {pdf_path.name}")
        tree = build_tree_from_pdf(pdf_path)
        all_docs.append({
            "source": pdf_path.name,
            "tree": tree
        })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "documents": all_docs}, f, indent=2)
    
    print(f"\n[+] Success! Knowledge tree built with {len(pdf_files)} documents.")
    print(f"[+] Saved to: {output_file}")

if __name__ == "__main__":
    index_all()