import re

JOBRIGHT_HINTS = ("jobright",)


def is_jobright(msg):
    return any(h in msg["addr"] or h in msg["name"].lower() for h in JOBRIGHT_HINTS)


def summarize(msg):
    """Short text for a notification, e.g. the job title from the subject."""
    subj = re.sub(r"\s+", " ", msg["subject"]).strip()
    return subj[:120]
