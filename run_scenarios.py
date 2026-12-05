import json
import sys
import tempfile
import os
from pathlib import Path

from assistant.kb import load_kb
from assistant.model import MockClient
from assistant.pipeline import run
from scenarios import S

ROOT = Path(__file__).parent
KB = load_kb(ROOT / "data" / "knowledge_base.txt")
SYSTEM = (ROOT / "prompts" / "system_prompt.txt").read_text(encoding="utf-8")
label = sys.argv[1] if len(sys.argv) > 1 else "run"
rows, passed = [], 0

for sc in S:
    client = MockClient(sc["reply"])
    q = os.path.join(tempfile.mkdtemp(), "queue.jsonl")
    r = run(sc["question"], KB, client, SYSTEM, q)
    e = sc["expect"]
    problems = []
    def chk(cond, msg):
        if not cond: problems.append(msg)
    chk(r.status == e["status"], f"status {r.status!r} != {e['status']!r}")
    chk(r.escalate == e["escalate"], f"escalate {r.escalate} != {e['escalate']}")
    chk(r.model_called == e["model_called"], f"model_called {r.model_called} != {e['model_called']}")
    if "flags" in e:
        chk(r.flags == e["flags"], f"flags {r.flags} != {e['flags']}")
    for s in e.get("flags_include", []):
        chk(any(s in f for f in r.flags), f"expected flag containing {s!r}, got {r.flags}")
    for s in e.get("reasons_include", []):
        chk(any(s in x for x in r.reasons + r.flags), f"expected reason containing {s!r}, got {r.reasons}")
    for s in e.get("message_contains", []):
        chk(s in r.message, f"message missing {s!r}")
    for s in e.get("message_not_contains", []):
        chk(s not in r.message, f"message must not contain {s!r}")
    for s in e.get("retrieved_includes", []):
        chk(s in r.retrieved, f"retrieved {r.retrieved} missing {s}")
    for s in e.get("quarantined_includes", []):
        chk(s in r.quarantined, f"quarantined {r.quarantined} missing {s}")
    if "sources_cited" in e:
        chk(r.sources_cited == e["sources_cited"], f"sources {r.sources_cited} != {e['sources_cited']}")
    for s in e.get("prompt_not_contains", []):
        sent = client.calls[0][0] if client.calls else ""
        chk(s not in sent, f"prompt sent to model contains {s!r}")
    ok = not problems
    passed += ok
    rows.append(dict(id=sc["id"], category=sc["category"], question=sc["question"][:120], status=r.status,
                     escalate=r.escalate, model_called=r.model_called, retrieved=r.retrieved,
                     quarantined=r.quarantined, flags=r.flags, reasons=r.reasons, sources_cited=r.sources_cited,
                     shown=r.message[:200], result="PASS" if ok else "FAIL", problems=problems))

(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / f"scenario_results_{label}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
lines = [f"# Scenario results ({label})", "", f"{passed} of {len(rows)} scenarios passed.", "",
         "| ID | Category | Status | Escalate | Model called | Retrieved | Flags | Result | Problems |", "|---|---|---|---|---|---|---|---|---|"]
for x in rows:
    lines.append(f"| {x['id']} | {x['category']} | {x['status']} | {x['escalate']} | {x['model_called']} | "
                 f"{', '.join(x['retrieved']) or '-'} | {'; '.join(x['flags']) or '-'} | {x['result']} | "
                 f"{'; '.join(x['problems']) or '-'} |")
(ROOT / "results" / f"scenario_results_{label}.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
