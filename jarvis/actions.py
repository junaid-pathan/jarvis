"""Execute parsed intents. Returns a short reply string for the UI."""
import datetime as dt
from . import db, priority, gcal


def run(con, intent):
    a = intent.get("action")
    if a == "list_tasks":
        tasks = priority.ranked(db.open_tasks(con))[:5]
        if not tasks:
            return "Nothing on your list. Nice."
        return "Top tasks: " + "; ".join(t["title"] for t in tasks)
    if a == "add_task" and intent.get("title"):
        db.add_task(con, intent["title"].strip().capitalize(), "voice", priority=60)
        return f"Added: {intent['title']}"
    if a == "add_event" and intent.get("title") and intent.get("when"):
        start = dt.datetime.fromisoformat(intent["when"]).astimezone()
        gcal.add_event(intent["title"], start)
        return f"On your calendar: {intent['title']}"
    if a == "complete":
        needle = (intent.get("title") or "").lower()
        for t in db.open_tasks(con):
            if needle and needle in t["title"].lower():
                db.set_status(con, t["id"], "done")
                return f"Done: {t['title']}"
        return "Couldn't find that task."
    return "Sorry, I didn't catch that."
