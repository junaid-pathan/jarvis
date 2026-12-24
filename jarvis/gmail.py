from googleapiclient.discovery import build
from email.utils import parseaddr
from .google_auth import get_credentials


def _svc():
    return build("gmail", "v1", credentials=get_credentials(), cache_discovery=False)


def recent_unread(max_results=25):
    """Unread inbox messages: id, sender name/address, subject, snippet."""
    svc = _svc()
    res = svc.users().messages().list(userId="me", q="is:unread in:inbox newer_than:7d", maxResults=max_results).execute()
    out = []
    for m in res.get("messages", []):
        msg = svc.users().messages().get(
            userId="me", id=m["id"], format="metadata", metadataHeaders=["From", "Subject"]
        ).execute()
        h = {x["name"]: x["value"] for x in msg["payload"]["headers"]}
        name, addr = parseaddr(h.get("From", ""))
        out.append({
            "id": m["id"],
            "name": name or addr,
            "addr": addr.lower(),
            "subject": h.get("Subject", "(no subject)"),
            "snippet": msg.get("snippet", ""),
        })
    return out
