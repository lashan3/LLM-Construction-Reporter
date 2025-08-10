import os
import requests

BASE_URL = "https://chatbot.ccbe.ed.tum.de"

def ask_llm(prompt: str):
    api_key = os.getenv("TUM_CHATBOT_API_KEY")
    if not api_key:
        raise ValueError("Missing TUM_CHATBOT_API_KEY environment variable.")
    url = f"{BASE_URL}/api/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "openai/gpt-4o",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 1000,
    }
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=30)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print("❌ LLM API call failed:", e)
        return "⚠️ Report generation failed due to LLM error."