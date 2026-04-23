import requests

def call_llm(prompt: str, model: str = "gemma3n:e2b"):
    """Sends the prompt to Ollama and ensures a JSON response."""
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json"  # Forces the model to respect the JSON schema
    }
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("response", "{}")
    except Exception as e:
        return f'{{"error": "Ollama connection failed: {str(e)}"}}'