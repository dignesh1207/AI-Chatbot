# Find the article chunks that best match a question, and decide if it is in scope.
# Try it:   python rag/retrieve.py "my wifi does not work"
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client

_index = None


def load_index():
    global _index
    if _index is None:
        with open(config.INDEX_FILE, encoding="utf-8") as f:
            _index = json.load(f)
    return _index


def cosine(a, b):
    dot = na = nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na == 0 or nb == 0:
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def retrieve(question, k=None):
    """Return the k best chunks, each with a cosine 'score' (higher = closer).

    TODO (team task): add BM25 word matching and fuse both rankings (hybrid search).
    Keep 'score' as the cosine score, because in_scope() uses it.
    """
    if k is None:
        k = config.TOP_K
    q_vec = ollama_client.embed(["search_query: " + question])[0]
    scored = []
    for chunk in load_index():
        item = {key: chunk[key] for key in chunk if key != "vector"}
        item["score"] = cosine(q_vec, chunk["vector"])
        scored.append(item)
    scored.sort(key=lambda c: c["score"], reverse=True)
    return scored[:k]


def in_scope(chunks):
    """True if the best chunk is similar enough to count as one of our topics."""
    return len(chunks) > 0 and max(c["score"] for c in chunks) >= config.MIN_SCORE


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "my wifi does not work"
    found = retrieve(question)
    for c in found:
        print(round(c["score"], 3), c["id"], "-", c["title"])
    print("in scope:", in_scope(found), "(MIN_SCORE =", config.MIN_SCORE, ")")
