import json
import time
import uuid


def add_ticket(path, question, reasons, sections, draft=None):
    ticket = {"ticket_id": uuid.uuid4().hex[:8], "created": time.strftime("%Y-%m-%d %H:%M:%S"),
              "question": question, "reasons": reasons, "sections": sections,
              "draft_answer": draft, "status": "open"}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(ticket) + "\n")
    return ticket["ticket_id"]


def list_tickets(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]
    except FileNotFoundError:
        return []


def close_ticket(path, ticket_id, note=""):
    """Mark one ticket closed with a note. Returns True if found."""
    tickets = list_tickets(path)
    found = False
    for t in tickets:
        if t["ticket_id"] == ticket_id and t["status"] == "open":
            t["status"] = "closed"
            t["closed"] = time.strftime("%Y-%m-%d %H:%M:%S")
            t["note"] = note
            found = True
    if found:
        with open(path, "w", encoding="utf-8") as f:
            for t in tickets:
                f.write(json.dumps(t) + "\n")
    return found
