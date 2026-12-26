import sqlite3
import time
from .config import DATA

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'manual',
  ref TEXT,
  due REAL,
  base_priority INTEGER NOT NULL DEFAULT 50,
  status TEXT NOT NULL DEFAULT 'open',
  snooze_until REAL NOT NULL DEFAULT 0,
  last_nudge REAL NOT NULL DEFAULT 0,
  nudges INTEGER NOT NULL DEFAULT 0,
  created REAL NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS tasks_ref ON tasks(source, ref) WHERE ref IS NOT NULL;
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
"""


def connect():
    con = sqlite3.connect(DATA / "jarvis.db", timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")  # readers don't block the writer across threads
    con.execute("PRAGMA busy_timeout=30000")
    con.executescript(SCHEMA)
    return con


def add_task(con, title, source="manual", ref=None, due=None, priority=50):
    try:
        cur = con.execute(
            "INSERT INTO tasks(title,source,ref,due,base_priority,created) VALUES(?,?,?,?,?,?)",
            (title, source, ref, due, priority, time.time()),
        )
        con.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        con.rollback()  # a failed insert leaves a write transaction open; release the lock
        return None


def open_tasks(con):
    return con.execute("SELECT * FROM tasks WHERE status='open'").fetchall()


def set_status(con, task_id, status):
    con.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))
    con.commit()


def snooze(con, task_id, minutes):
    con.execute("UPDATE tasks SET snooze_until=? WHERE id=?", (time.time() + minutes * 60, task_id))
    con.commit()


def mark_nudged(con, task_id):
    con.execute("UPDATE tasks SET last_nudge=?, nudges=nudges+1 WHERE id=?", (time.time(), task_id))
    con.commit()


def get_kv(con, k, default=None):
    r = con.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default


def set_kv(con, k, v):
    con.execute("INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))
    con.commit()
