import os
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def get_all_valid_models(api_key):
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        response = requests.get(url, verify=False)
        data = response.json()
        
        valid_models = []
        for model in data.get("models", []):
            if "generateContent" in model.get("supportedGenerationMethods", []):
                valid_models.append(model["name"])
                
        # Sort so we try the cheapest/most accessible ones first to avoid 429 Limit 0 errors
        priority = ["models/gemini-1.5-flash-8b", "models/gemini-1.0-pro", "models/gemini-pro"]
        ordered = [m for m in priority if m in valid_models] + [m for m in valid_models if m not in priority]
        
        return ordered if ordered else ["models/gemini-1.5-flash-8b"]
    except Exception:
        return ["models/gemini-1.5-flash-8b"]

def init_llm():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("WARNING: GEMINI_API_KEY environment variable not set. Chat features will not work until it is provided.")
        return False
    return True

def chat_with_codebase(source_code: str, history: list, new_message: str):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "Error: `GEMINI_API_KEY` environment variable is not set. Please set it in your environment or a `.env` file and restart the server to use the chatbot."
        
    prompt = f"System: You are an expert AI assistant tasked with answering questions about the following Python codebase:\n\n```python\n{source_code}\n```\n\nHelp the user understand the architecture, functions, and relationships within this code. Be concise, accurate, and format code snippets in markdown.\n\n"
    for msg in history:
        role = "User" if msg["role"] == "user" else "Assistant"
        prompt += f"{role}: {msg['content']}\n\n"
    prompt += f"User: {new_message}\n\nAssistant:"
        
    models_to_try = get_all_valid_models(api_key)
    last_error = ""

    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:generateContent?key={api_key}"
        try:
            response = requests.post(url, json=payload, headers={'Content-Type': 'application/json'}, verify=False)
            data = response.json()
            
            # If successful, return the text immediately!
            if response.status_code == 200:
                text = data['candidates'][0]['content']['parts'][0]['text']
                return f"*(Successfully bypassed quotas using `{model_name}`)*\n\n" + text
            
            # Record the error and continue to the next model in the loop
            last_error = f"**API Error ({response.status_code}):** {data.get('error', {}).get('message', 'Unknown')} (Model: {model_name})"
        except Exception as e:
            last_error = f"**Error:** {str(e)} (Model: {model_name})"
            
    # If the loop finishes and EVERYTHING failed, return the very last error
    return f"**CRITICAL FATAL:** Exhausted all available models dynamically. You appear to be blocked from the free tier entirely on this account.\n{last_error}"
