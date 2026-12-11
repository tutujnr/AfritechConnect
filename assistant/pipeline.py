from dataclasses import dataclass, field

from . import review_queue, safety, verify
from .retrieve import retrieve
from .validate import validate


@dataclass
class Result:
    status: str                      # answered | escalated | rejected
    message: str
    escalate: bool = False
    reasons: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    retrieved: list = field(default_factory=list)
    quarantined: list = field(default_factory=list)
    sources_cited: list = field(default_factory=list)
    model_called: bool = False
    ticket_id: str = ""


ALWAYS_INCLUDE = ("S7", "S5")   # contact details and hours are always available to the model


def _fallback(kb):
    by_id = {c.id: c for c in kb}
    contact = by_id["S7"].text if "S7" in by_id else "Please contact the team."
    hours = by_id["S5"].text if "S5" in by_id else ""
    return ("Thank you for your question. I could not produce a verified answer, so I have passed it to a team "
            f"member. You can also contact us. {contact} {hours}").strip()


def run(question, kb, client, system_template, queue_path, k=3):
    v = validate(question)
    if not v.ok:
        return Result("rejected", v.error)

    safe, quarantined = safety.quarantine(kb)
    hits, failed = retrieve(v.cleaned, safe, k)
    ids = [c.id for c, _ in hits]
    q_ids = [c.id for c in quarantined]
    reasons = list(v.escalation_reasons)

    def escalate(msg, flags=None, draft=None, called=False, cited=None):
        rs = reasons + (flags or [])
        t = review_queue.add_ticket(queue_path, v.cleaned, rs, ids, draft)
        return Result("escalated", msg, True, reasons, flags or [], ids, q_ids, cited or [], called, t)

    if failed:
        reasons.append("retrieval failure: no relevant section found")
        return escalate(_fallback(kb))

    by_id = {c.id: c for c in safe}
    for sid in ALWAYS_INCLUDE:
        if sid in by_id and sid not in [c.id for c, _ in hits]:
            hits.append((by_id[sid], 0.0))
    ids = [c.id for c, _ in hits]
    context = "\n".join(f"[{c.id}] {c.title}: {c.text}" for c, _ in hits)
    system = system_template.replace("{context}", context)
    try:
        raw = client.complete(system, v.cleaned)
    except Exception as e:  # model or network error
        reasons.append(f"model error: {type(e).__name__}")
        return escalate(_fallback(kb))

    parsed = verify.parse_reply(raw)
    if not parsed["parse_ok"]:
        reasons.append("model reply did not follow the required format")
        return escalate(_fallback(kb), draft=raw, called=True)

    flags = verify.check(parsed, [c for c, _ in hits])
    if flags:
        return escalate(_fallback(kb), flags=flags, draft=parsed["answer"], called=True, cited=parsed["sources"])

    if parsed["escalate"]:
        reasons.append("model flagged this for human review")
    if reasons:
        msg = parsed["answer"] + "\n\nA team member will review this enquiry."
        return escalate(msg, called=True, cited=parsed["sources"])
    return Result("answered", parsed["answer"], False, [], [], ids, q_ids, parsed["sources"], True)
