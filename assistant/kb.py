from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    text: str


def load_kb(path):
    """Load chunks from a file with lines of the form: ID | TITLE | TEXT."""
    chunks = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split("|", 2)]
            if len(parts) != 3 or not all(parts):
                raise ValueError(f"Malformed knowledge base line {n}: {line[:60]}")
            chunks.append(Chunk(*parts))
    ids = [c.id for c in chunks]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate section IDs in knowledge base")
    return chunks
