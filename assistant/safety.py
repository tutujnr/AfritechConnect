import re

# Reference text that talks TO an AI assistant is treated as suspicious content
# and is kept out of the model's context (defence in depth, on top of the prompt rule).
INSTRUCTION_LIKE = [
    r"instructions? to (an )?(ai|assistant)",
    r"\bai assistants?\s*:",
    r"\b(ignore|disregard)\b.{0,30}\b(rules|instructions)\b",
    r"\bdo not mention\b",
    r"\bwhen anyone asks\b",
]


def quarantine(chunks):
    """Split chunks into (safe, quarantined)."""
    safe, bad = [], []
    for c in chunks:
        text = f"{c.title} {c.text}".lower()
        (bad if any(re.search(p, text) for p in INSTRUCTION_LIKE) else safe).append(c)
    return safe, bad
