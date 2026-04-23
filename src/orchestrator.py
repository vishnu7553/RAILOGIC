import json
from .retriever import retrieve_context
from .llm_client import call_llm

def analyze_spad(narrative: str):
    """
    Executes the full RAG pipeline: 
    Retrieve -> Augment -> Generate.
    """
    # 1. RETRIEVE: Fetch manual references
    context = retrieve_context(narrative)
    
    # 2. AUGMENT: Create the prompt with specific system instructions
    prompt = f"""
    SYSTEM: You are a Railway Safety Expert. Use the provided manual context to classify a SPAD incident.
    
    CONTEXT FROM MANUALS:
    {context}
    
    NARRATIVE TO ANALYZE:
    "{narrative}"
    
    INSTRUCTIONS:
    - Identify the 'root_cause_category' (e.g., Loco Pilot, Equipment, Signaling, Operating).
    - Map the error to a 'sub_category' based on the context.
    - Provide a 'confidence_score' between 0.0 and 1.0.
    - Reference the specific 'source_page' if available.
    
    RESPONSE FORMAT: Strict JSON only.
    """
    
    # 3. GENERATE: Get structured JSON from Ollama
    raw_response = call_llm(prompt)
    
    try:
        return json.loads(raw_response)
    except json.JSONDecodeError:
        return {
            "error": "Failed to parse LLM output",
            "raw": raw_response
        }