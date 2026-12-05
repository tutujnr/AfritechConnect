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
