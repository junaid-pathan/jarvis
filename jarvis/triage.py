"""Turn fetched emails/events into tasks and Jobright alerts."""
import time
from . import db, jobright

PRIORITY_WORDS = ("interview", "offer", "deadline", "due", "urgent", "action required", "assessment", "recruiter")
ACADEMIC_HINTS = ("prof", "professor", "advisor", "dean", "registrar", "ta ")


def email_priority(cfg, msg):
    """Return base priority, or None to ignore."""
    addr, name, subj = msg["addr"], msg["name"].lower(), msg["subject"].lower()
    if any(x in addr for x in cfg["ignore_senders"]):
        return None
    p = 50
    if addr in [s.lower() for s in cfg["priority_senders"]]:
        p += 30
    if addr.endswith("umass.edu") and not addr.startswith(("noreply", "no-reply")):
        p += 10
    if any(h in name for h in ACADEMIC_HINTS):
        p += 15
    if any(w in subj for w in PRIORITY_WORDS):
        p += 20
    return min(p, 95)


def process_emails(con, cfg, msgs, notify):
    new = 0
    for m in msgs:
        if jobright.is_jobright(m):
            if db.add_task(con, "New job: " + jobright.summarize(m), "jobright", m["id"], priority=45):
                notify("Jobright", jobright.summarize(m))
                new += 1
            continue
        p = email_priority(cfg, m)
        if p is None:
            continue
        if db.add_task(con, f"Reply to {m['name']}: {m['subject']}", "email", m["id"], priority=p):
            new += 1
    return new


def process_events(con, events):
    new = 0
    for e in events:
        if db.add_task(con, f"Event: {e['title']}", "calendar", e["id"], due=e["start"], priority=40):
            new += 1
    return new
