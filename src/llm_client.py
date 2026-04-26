import requests

def get_available_models():
    """
    Returns a dictionary of available models categorized by provider.
    """
    models = {
        "ollama": [],
        "openai": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        "gemini": ["gemini-1.5-pro-latest", "gemini-1.5-flash-latest"]
    }

    # Fetch Ollama models
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        if r.status_code == 200:
            data = r.json()
            models["ollama"] = [m["name"] for m in data.get("models", [])]
    except Exception:
        pass  # Ollama offline or unreachable

    return models

def call_llm(prompt: str, provider: str = "ollama", model_name: str = "gemma3n:e2b", api_key: str = None):
    """
    Routes the prompt to the specified LLM provider and returns the raw string response.
    """
    provider = provider.lower()

    if provider == "ollama":
        return _call_ollama(prompt, model_name)
    elif provider == "openai":
        return _call_openai(prompt, model_name, api_key)
    elif provider == "gemini":
        return _call_gemini(prompt, model_name, api_key)
    else:
        return f'{{"error": "Unsupported provider: {provider}"}}'

def _call_ollama(prompt: str, model: str):
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("response", "[]")
    except Exception as e:
        return f'{{"error": "Ollama connection failed: {str(e)}"}}'

def _call_openai(prompt: str, model: str, api_key: str):
    if not api_key:
        return '{"error": "OpenAI API key is required"}'

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"}
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f'{{"error": "OpenAI API failed: {str(e)}"}}'

def _call_gemini(prompt: str, model: str, api_key: str):
    if not api_key:
        return '{"error": "Gemini API key is required"}'

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    headers = {
        "Content-Type": "application/json"
    }
    
    # Gemini requires specific JSON structure and prompt engineering to return clean JSON
    gemini_prompt = prompt + "\n\nCRITICAL INSTRUCTION: Return ONLY valid JSON. Do not use markdown blocks like ```json."
    
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": gemini_prompt}
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json"
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f'{{"error": "Gemini API failed: {str(e)}"}}'