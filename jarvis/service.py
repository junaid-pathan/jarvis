"""Background loop: poll mail + calendar, build tasks, fire nudges."""
import threading
import time
from . import db, triage, nudger, ntfy, gmail, gcal


class Service(threading.Thread):
    def __init__(self, cfg, on_nudge, on_error=print):
        super().__init__(daemon=True)
        self.cfg, self.on_nudge, self.on_error = cfg, on_nudge, on_error
        self._halt = threading.Event()
        self.last_poll = 0

    def stop(self):
        self._halt.set()

    def poll(self, con):
        def notify(title, msg):
            ntfy.push(self.cfg, title, msg)
            self.on_nudge(title, msg)
        triage.process_emails(con, self.cfg, gmail.recent_unread(), notify)
        triage.process_events(con, gcal.upcoming())

    def run(self):
        con = db.connect()  # sqlite connection must live in this thread
        while not self._halt.is_set():
            now = time.time()
            if now - self.last_poll > self.cfg["poll_minutes"] * 60:
                try:
                    self.poll(con)
                except Exception as e:
                    self.on_error(f"poll failed: {e}")
                self.last_poll = now
            for t in nudger.due_for_nudge(db.open_tasks(con)):
                db.mark_nudged(con, t["id"])
                self.on_nudge("Jarvis", t["title"])
                if t["nudges"] >= 2:
                    ntfy.push(self.cfg, "Still pending", t["title"], priority=4)
            self._halt.wait(30)
