import json
from .retriever import retrieve_context
from .llm_client import call_llm

def analyze_spad(narrative: str, provider: str = "ollama", model_name: str = "gemma3n:e2b", api_key: str = None):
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
    - Identify all distinct SPAD incidents within the narrative. If the text covers multiple days or distinct events, process each one separately.
    - For each incident, identify the 'root_cause_category' (e.g., Loco Pilot, Equipment, Signaling, Operating).
    - Map the error to a 'sub_category' based on the context.
    - Provide a 'confidence_score' between 0.0 and 1.0.
    - Reference the specific 'source_page' if available.
    - If the narrative is gibberish, random text (e.g. 'asdfghjkl'), or completely unrelated to a railway incident, return an empty array [].
    
    RESPONSE FORMAT: 
    Return a STRICT JSON ARRAY of objects, where each object represents one incident.
    Example: [{{"root_cause_category": "...", "sub_category": "...", "confidence_score": 0.9, "source_page": "..."}}]
    """
    
    # 3. GENERATE: Get structured JSON from LLM
    raw_response = call_llm(prompt, provider=provider, model_name=model_name, api_key=api_key)
    
    try:
        return json.loads(raw_response)
    except json.JSONDecodeError:
        return {
            "error": "Failed to parse LLM output",
            "raw": raw_response
        }