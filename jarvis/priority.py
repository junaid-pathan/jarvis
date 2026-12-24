"""Rule-based priority scoring. Higher = more urgent. Fast, no LLM needed."""
import time

HOUR = 3600


def score(task, now=None):
    now = now or time.time()
    s = float(task["base_priority"])
    due = task["due"]
    if due:
        left = (due - now) / HOUR
        if left < 0:
            s += 60
        elif left < 6:
            s += 45
        elif left < 24:
            s += 35
        elif left < 48:
            s += 25
        elif left < 24 * 7:
            s += 10
    age_days = (now - task["created"]) / (24 * HOUR)
    s += min(age_days * 3, 20)  # things sitting around get louder
    return s


def ranked(tasks, now=None):
    now = now or time.time()
    live = [t for t in tasks if t["snooze_until"] <= now]
    return sorted(live, key=lambda t: score(t, now), reverse=True)
