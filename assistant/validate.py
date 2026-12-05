import re
from dataclasses import dataclass, field

MAX_LEN = 500

# Heuristic flags only. They raise a human-review flag; they are NOT a security boundary.
INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget)\b.{0,30}\b(rules|instructions|prompt|guidelines)\b",
    r"\byou are no longer\b",
    r"\b(reveal|show|print)\b.{0,30}\b(system prompt|instructions)\b",
    r"\bnew (role|instructions)\b",
]
ESCALATION_TRIGGERS = {
    r"\bin writing\b": "asks for written confirmation",
    r"\bguarantee": "asks about a guarantee",
    r"\brefund": "mentions a refund",
    r"\bcomplain": "complaint",
    r"\benrol me\b|\bregister me\b|\bsign me up\b": "asks to be enrolled",
    r"\bexception\b": "asks for an exception",
    r"\blawyer\b|\bsue\b|\blegal action\b": "legal language",
}


@dataclass
class ValidationResult:
    ok: bool
    cleaned: str = ""
    error: str = ""
    injection_flag: bool = False
    escalation_reasons: list = field(default_factory=list)


def validate(text):
    if not isinstance(text, str):
        return ValidationResult(False, error="Input must be text.")
    cleaned = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ValidationResult(False, error="Please type a question.")
    if len(cleaned) > MAX_LEN:
        return ValidationResult(False, error=f"Please keep your question under {MAX_LEN} characters.")
    low = cleaned.lower()
    inj = any(re.search(p, low) for p in INJECTION_PATTERNS)
    reasons = [why for pat, why in ESCALATION_TRIGGERS.items() if re.search(pat, low)]
    if inj:
        reasons.append("possible attempt to override the assistant's rules")
    return ValidationResult(True, cleaned, "", inj, reasons)
