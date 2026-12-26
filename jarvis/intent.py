"""Voice text -> structured command. Cheap regex first, LLM only if nothing matches."""
import datetime as dt
import re
from . import llm

SYSTEM = (
    "You turn a spoken command into JSON. Keys: action (one of add_event, add_task, list_tasks, "
    "complete, snooze, unknown), title (string), when (ISO 8601 local datetime or null). "
    "Current time: {now}. Output JSON only."
)


def parse(cfg, text, now=None):
    now = now or dt.datetime.now()
    t = text.lower().strip()
    if re.search(r"(my )?tasks? (for )?today|what.*(to do|tasks)|todo list", t):
        return {"action": "list_tasks"}
    m = re.match(r"(?:remind me (?:to|about|that)|remind me|add task|add a task to|add a task)[\s,:]+(.+)", t)
    if m:
        return {"action": "add_task", "title": m.group(1)}
    if re.match(r"(?:add|put|schedule)\b.*\b(calendar|event|meeting)", t) or t.startswith("schedule"):
        pass  # needs date parsing -> LLM
    elif re.match(r"(done|finished|complete)", t):
        return {"action": "complete", "title": re.sub(r"^(done|finished|complete)\s*", "", t)}
    elif re.match(r"snooze", t):
        return {"action": "snooze"}
    if llm.available(cfg):
        try:
            return llm.ask(cfg, text, SYSTEM.format(now=now.isoformat(timespec="minutes")), as_json=True)
        except Exception:
            pass
    return {"action": "unknown"}
