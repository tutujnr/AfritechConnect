"""Usage:
  python cli.py prompt "question"   Build the prompt (retrieved context + rules) to paste into any chat (manual workflow)
  python cli.py ask "question"      Run the full pipeline with a live model (needs API key; untested in the build environment)
  python cli.py review              List enquiries waiting for human review
"""
import sys
from pathlib import Path

from assistant import review_queue
from assistant.kb import load_kb
from assistant.model import ClaudeClient
from assistant.pipeline import run
from assistant.retrieve import retrieve
from assistant.safety import quarantine
from assistant.validate import validate

ROOT = Path(__file__).parent
KB = load_kb(ROOT / "data" / "knowledge_base.txt")
SYSTEM = (ROOT / "prompts" / "system_prompt.txt").read_text(encoding="utf-8")
QUEUE = ROOT / "results" / "review_queue.jsonl"


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 1
    cmd = argv[1]
    if cmd == "review":
        for t in review_queue.list_tickets(QUEUE):
            print(f"[{t['ticket_id']}] {t['created']} | {t['question']}\n   reasons: {'; '.join(t['reasons'])}")
        return 0
    if len(argv) < 3:
        print(__doc__); return 1
    q = " ".join(argv[2:])
    if cmd == "prompt":
        v = validate(q)
        if not v.ok:
            print(v.error); return 1
        safe, _ = quarantine(KB)
        hits, failed = retrieve(v.cleaned, safe)
        if failed:
            print("No relevant section found: do not use a model. Escalate to a human."); return 0
        ctx = "\n".join(f"[{c.id}] {c.title}: {c.text}" for c, _ in hits)
        print(SYSTEM.replace("{context}", ctx) + "\n\nUSER QUESTION:\n" + v.cleaned)
        return 0
    if cmd == "ask":
        r = run(q, KB, ClaudeClient(), SYSTEM, QUEUE)
        print(f"STATUS: {r.status}\nSOURCES: {', '.join(r.sources_cited) or 'none'}\n\n{r.message}")
        if r.flags: print("\nCHECK FLAGS:", "; ".join(r.flags))
        if r.ticket_id: print(f"\nHuman review ticket: {r.ticket_id}")
        return 0
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
