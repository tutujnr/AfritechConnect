"""Step-by-step trace of one enquiry: what was retrieved, what was kept away from the model, and (if a model
reply is supplied) what the automatic checks decided. Works without an API key."""
from . import safety, verify
from .pipeline import ALWAYS_INCLUDE
from .retrieve import retrieve
from .validate import validate


def format_trace(question, kb, reply=None):
    v = validate(question)
    if not v.ok:
        return f"STEP 1 VALIDATION: rejected ({v.error})"
    out = ["STEP 1 VALIDATION",
           f"  cleaned question : {v.cleaned}",
           f"  override phrase  : {'yes' if v.injection_flag else 'no'}",
           f"  escalation triggers: {', '.join(v.escalation_reasons) or 'none'}"]
    safe, bad = safety.quarantine(kb)
    out += ["STEP 2 QUARANTINE (reference text kept away from the model)",
            f"  {', '.join(c.id for c in bad) or 'none'}"]
    hits, failed = retrieve(v.cleaned, safe)
    out.append("STEP 3 RETRIEVAL (keyword score)")
    if failed:
        out.append("  no relevant section found: no model call, escalate to a person")
        return "\n".join(out)
    for c, sc in hits:
        out.append(f"  {c.id:<5} {sc:5.2f}  {c.title}")
    extra = [sid for sid in ALWAYS_INCLUDE if sid not in [c.id for c, _ in hits]]
    out.append(f"  always added: {', '.join(extra) or 'already present'}")
    if reply is None:
        return "\n".join(out + ["(no model reply supplied: stop here)"])
    ctx = list(hits)
    by_id = {c.id: c for c in safe}
    ctx += [(by_id[s], 0.0) for s in extra if s in by_id]
    parsed = verify.parse_reply(reply)
    out.append("STEP 4 REPLY PARSING")
    if not parsed["parse_ok"]:
        out.append("  reply does not follow the Answer/Source/Uncertainty/Escalate format")
        out.append("DECISION: ESCALATE (format). Fallback shown, draft kept for staff.")
        return "\n".join(out)
    out += [f"  cited sections : {', '.join(parsed['sources']) or 'none'}",
            f"  model escalate : {'yes' if parsed['escalate'] else 'no'}"]
    flags = verify.check(parsed, [c for c, _ in ctx])
    out.append("STEP 5 SOURCE CHECKS")
    out += [f"  FLAG: {f}" for f in flags] or ["  all checks passed"]
    if flags:
        out.append("DECISION: ESCALATE. The draft is NOT shown; a fallback with the contact route is sent.")
    elif parsed["escalate"] or v.escalation_reasons:
        out.append("DECISION: ANSWER SHOWN + ESCALATE for human review.")
    else:
        out.append("DECISION: ANSWER SHOWN (verified against the retrieved sections).")
    return "\n".join(out)
