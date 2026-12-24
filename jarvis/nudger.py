"""Decides when to re-pop a task. Escalates: the longer ignored, the more often."""
import time
from . import priority


def interval_minutes(task):
    n = task["nudges"]
    return max(5, 60 // (n + 1))  # 60, 30, 20, 15, 12, 10 ... min 5


def due_for_nudge(tasks, now=None, top=3):
    now = now or time.time()
    out = []
    for t in priority.ranked(tasks, now)[:top]:
        if now - t["last_nudge"] >= interval_minutes(t) * 60:
            out.append(t)
    return out
