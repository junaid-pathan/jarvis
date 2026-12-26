import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
CONFIG_FILE = DATA / "config.json"

DEFAULTS = {
    "name": "",
    "wake_word": "jarvis",
    "ntfy_topic": "",
    "ntfy_server": "https://ntfy.sh",
    "ollama_model": "qwen2.5:3b",
    "ollama_url": "http://localhost:11434",
    "whisper_model": "base.en",
    "poll_minutes": 5,
    "nudge_minutes": [30, 15, 5],
    "priority_senders": [],
    "ignore_senders": ["noreply", "no-reply", "newsletter", "promo"],
}


def load():
    cfg = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        cfg.update(json.loads(CONFIG_FILE.read_text()))
    return cfg


def save(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2))
