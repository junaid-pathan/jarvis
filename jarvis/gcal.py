import datetime as dt
from googleapiclient.discovery import build
from .google_auth import get_credentials


def _svc():
    return build("calendar", "v3", credentials=get_credentials(), cache_discovery=False)


def upcoming(days=7):
    now = dt.datetime.now(dt.timezone.utc)
    res = _svc().events().list(
        calendarId="primary", timeMin=now.isoformat(),
        timeMax=(now + dt.timedelta(days=days)).isoformat(),
        singleEvents=True, orderBy="startTime", maxResults=50,
    ).execute()
    out = []
    for e in res.get("items", []):
        s = e["start"].get("dateTime") or e["start"].get("date")
        start = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if start.tzinfo is None:
            start = start.astimezone()
        out.append({"id": e["id"], "title": e.get("summary", "(busy)"), "start": start.timestamp()})
    return out


def add_event(title, start, minutes=60):
    """start: aware datetime."""
    end = start + dt.timedelta(minutes=minutes)
    body = {"summary": title, "start": {"dateTime": start.isoformat()}, "end": {"dateTime": end.isoformat()}}
    return _svc().events().insert(calendarId="primary", body=body).execute()
