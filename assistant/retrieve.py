import math
import re
from collections import Counter

STOP = set("""a an the is are am was be to of and or in on at for from with do does did i you your my me we our
it this that can what when how which who where will would should could please about any if as by so not no have
has had there their they them tell then than also just""".split())

SYNONYMS = {
    "cost": "fee", "costs": "fee", "price": "fee", "pay": "fee", "paid": "fee", "charge": "fee", "much": "fee",
    "apply": "application", "applying": "application", "applications": "application",
    "opening": "open", "sunday": "weekend", "sundays": "weekend", "weekends": "weekend",
}

MIN_SCORE = 1.0   # calibrated by hand on a few example questions: not a validated value


def tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP:
            continue
        w = SYNONYMS.get(w, w)
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def retrieve(question, chunks, k=3):
    """BM25-style keyword retrieval. Returns (hits, failed): hits is a list of (chunk, score)."""
    docs = [Counter(tokens(f"{c.title} {c.text}")) for c in chunks]
    n = len(docs)
    avg = sum(sum(d.values()) for d in docs) / max(n, 1)
    q = set(tokens(question))
    df = {t: sum(1 for d in docs if t in d) for t in q}
    scored = []
    for c, d in zip(chunks, docs):
        length = sum(d.values())
        s = 0.0
        for t in q:
            if t in d:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                tf = d[t]
                s += idf * (tf * 2.5) / (tf + 1.5 * (0.25 + 0.75 * length / avg))
        if s > 0:
            scored.append((c, s))
    scored.sort(key=lambda x: -x[1])
    hits = scored[:k]
    failed = (not hits) or hits[0][1] < MIN_SCORE
    return hits, failed
