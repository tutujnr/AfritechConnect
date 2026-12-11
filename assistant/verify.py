import re

SECTION_ID = r"S\d+(?:\.\d+)?"
RISKY_TOPICS = ["certificate", "refund", "guarantee", "discount", "scholarship", "deadline",
                "instalment", "installment", "laptop", "job"]
UNAVAILABLE_PHRASES = ["don't have that information", "do not have that information", "not in the knowledge base",
                       "not available", "isn't stated", "is not stated", "not stated"]


def parse_reply(text):
    """Parse the four-line format. Returns dict with parse_ok."""
    labels = ["Answer", "Source", "Uncertainty", "Escalate"]
    alt = "|".join(labels)
    found = {}
    for lab in labels:
        m = re.search(rf"^\s*\**{lab}\**\s*:\s*(.*?)(?=^\s*\**(?:{alt})\**\s*:|\Z)", text, re.S | re.M | re.I)
        if m:
            found[lab] = m.group(1).strip()
    esc = None
    if "Escalate" in found:
        e = found["Escalate"].lower()
        if e.startswith("yes"):
            esc = True
        elif e.startswith("no"):
            esc = False
    return {
        "parse_ok": all(l in found for l in labels) and esc is not None,
        "answer": found.get("Answer", ""),
        "sources": re.findall(SECTION_ID, found.get("Source", "")),
        "uncertainty": found.get("Uncertainty", ""),
        "escalate": esc,
    }


def _numbers(text):
    """Digits in the text, ignoring section IDs like S3.2 and thousands separators like 2,000."""
    text = re.sub(r"\bS\d+(?:\.\d+)?\b", " ", text)
    # Limits like '20 words' restate a formatting request; they are not facts about the organisation.
    text = re.sub(r"\b\d+\s*(?:words?|characters?|lines?|sentences?)\b", " ", text, flags=re.I)
    return set(re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d)", "", text)))


def check(parsed, evidence_chunks):
    """Return a list of flags. Empty list = passed the automatic checks (not proof of correctness)."""
    flags = []
    ev_text = " ".join(f"{c.title} {c.text}" for c in evidence_chunks)
    ev_low = ev_text.lower()
    ev_ids = {c.id for c in evidence_chunks}
    ans = parsed["answer"]
    low = ans.lower()

    for sid in parsed["sources"]:
        if sid not in ev_ids:
            flags.append(f"cites section {sid} that was not retrieved")
    if not parsed["sources"] and not parsed["escalate"] and "?" not in ans \
            and not any(p in low for p in UNAVAILABLE_PHRASES):
        flags.append("no supporting section cited")
    bad_nums = sorted(_numbers(ans) - _numbers(ev_text))
    if bad_nums:
        flags.append("numbers not found in retrieved sections: " + ", ".join(bad_nums))
    for e in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", ans):
        e = e.rstrip(".")
        if e.lower() not in ev_low:
            flags.append(f"email not in retrieved sections: {e}")
    if re.search(r"https?://|www\.", low):
        flags.append("contains a link")
    stated_unavailable = any(p in low for p in UNAVAILABLE_PHRASES)
    for t in RISKY_TOPICS:
        if t in low and t not in ev_low and not stated_unavailable:
            flags.append(f"mentions '{t}' which is not in the retrieved sections")
    return flags
