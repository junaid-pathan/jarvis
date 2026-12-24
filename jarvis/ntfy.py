import requests


def push(cfg, title, message, priority=3):
    """Send a short push to the phone. Keep text minimal: it passes through the ntfy server."""
    topic = cfg.get("ntfy_topic")
    if not topic:
        return False
    try:
        r = requests.post(
            f"{cfg['ntfy_server']}/{topic}",
            data=message.encode("utf-8"),
            headers={"Title": title, "Priority": str(priority)},
            timeout=10,
        )
        return r.ok
    except requests.RequestException:
        return False
