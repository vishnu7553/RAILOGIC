import json
from pathlib import Path

def search_recursive(nodes, query_terms, results):
    """Deep search through the nested tree for keyword matches."""
    for node in nodes:
        # Calculate relevance score based on keyword matches in title and content
        title_score = sum(2 for term in query_terms if term.lower() in node["title"].lower())
        content_score = sum(1 for term in query_terms if term.lower() in node.get("content", "").lower())
        total_score = title_score + content_score

        if total_score > 0:
            results.append({
                "score": total_score,
                "title": node["title"],
                "content": node.get("content", "")[:800],  # Context window per section
                "page": node["page"]
            })
        
        # Check children if they exist
        if node.get("children"):
            search_recursive(node["children"], query_terms, results)

def retrieve_context(narrative: str):
    """Loads the knowledge tree and finds the top 3 relevant sections."""
    tree_path = Path("Knowledge/knowledge_tree.json")
    if not tree_path.exists():
        return "Error: Knowledge tree not found. Please run the indexer."

    with open(tree_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Simple tokenization: filter out short stop words
    query_terms = [word.strip(",.?!") for word in narrative.split() if len(word) > 3]
    all_matches = []
    
    for doc in data["documents"]:
        search_recursive(doc["tree"], query_terms, all_matches)
    
    # Sort by highest score first
    all_matches.sort(key=lambda x: x["score"], reverse=True)
    
    if not all_matches:
        return "No specific manual reference found for this incident."

    # Format the top 3 results for the LLM
    context_blocks = []
    for m in all_matches[:3]:
        block = f"--- SECTION: {m['title']} (Page {m['page']}) ---\n{m['content']}"
        context_blocks.append(block)
    
    return "\n\n".join(context_blocks)