"""Small local model via Ollama, used only for fuzzy cases (voice intent, date parsing)."""
import json
import requests


def ask(cfg, prompt, system="", as_json=False, timeout=120):
    body = {
        "model": cfg["ollama_model"],
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": 0.1},
    }
    if as_json:
        body["format"] = "json"
    r = requests.post(f"{cfg['ollama_url']}/api/generate", json=body, timeout=timeout)
    r.raise_for_status()
    text = r.json()["response"]
    return json.loads(text) if as_json else text


def available(cfg):
    try:
        return requests.get(cfg["ollama_url"], timeout=2).ok
    except requests.RequestException:
        return False
