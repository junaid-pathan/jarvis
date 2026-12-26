import time
from jarvis import db, priority, triage, intent, nudger
from jarvis.config import DEFAULTS


def mem():
    import sqlite3
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(db.SCHEMA)
    return con


def test_due_soon_ranks_first():
    con = mem()
    db.add_task(con, "later", due=time.time() + 9 * 86400)
    db.add_task(con, "soon", due=time.time() + 3600)
    assert priority.ranked(db.open_tasks(con))[0]["title"] == "soon"


def test_snooze_hides_task():
    con = mem()
    i = db.add_task(con, "x")
    db.snooze(con, i, 60)
    assert priority.ranked(db.open_tasks(con)) == []


def test_dedupe_by_ref():
    con = mem()
    assert db.add_task(con, "a", "email", "1")
    assert db.add_task(con, "a", "email", "1") is None


def test_jobright_notifies_once():
    con = mem()
    sent = []
    m = {"id": "9", "name": "Jobright", "addr": "hi@jobright.ai", "subject": "New job: SWE Intern", "snippet": ""}
    triage.process_emails(con, DEFAULTS, [m], lambda t, s: sent.append(s))
    triage.process_emails(con, DEFAULTS, [m], lambda t, s: sent.append(s))
    assert len(sent) == 1


def test_newsletter_ignored():
    m = {"id": "1", "name": "Promo", "addr": "newsletter@shop.com", "subject": "sale", "snippet": ""}
    assert triage.email_priority(DEFAULTS, m) is None


def test_professor_interview_high():
    m = {"id": "2", "name": "Prof Smith", "addr": "smith@umass.edu", "subject": "Interview deadline", "snippet": ""}
    assert triage.email_priority(DEFAULTS, m) >= 90


def test_intents():
    assert intent.parse(DEFAULTS, "remind me to email my advisor")["action"] == "add_task"
    assert intent.parse(DEFAULTS, "what are my tasks for today")["action"] == "list_tasks"


def test_nudges_escalate():
    assert nudger.interval_minutes({"nudges": 0}) > nudger.interval_minutes({"nudges": 5})


def test_marketing_has_no_signal():
    m = {"id": "3", "name": "CVS", "addr": "extracare@mystore.cvs.com", "subject": "$4 off", "snippet": ""}
    assert triage.email_priority(DEFAULTS, m) is None


def test_campus_mail_becomes_task():
    m = {"id": "4", "name": "Campuswire", "addr": "team@campuswiremail.com", "subject": "Final Exam grades are out", "snippet": ""}
    assert triage.email_priority(DEFAULTS, m) is not None


def test_remind_variants():
    for phrase in ("remind me to email my advisor", "remind me about the lab report", "Remind me, call the bank"):
        assert intent.parse(DEFAULTS, phrase)["action"] == "add_task"


def test_duplicate_insert_releases_lock():
    con = mem()
    db.add_task(con, "a", "email", "1")
    db.add_task(con, "a", "email", "1")
    assert not con.in_transaction
