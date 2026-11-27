# Find the article chunks that best match a question.
#   from rag.retrieve import retrieve
#   retrieve("my wifi does not work", k=3)
# Try it from the command line:   python rag/retrieve.py "my wifi does not work"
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
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na == 0 or nb == 0:
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def retrieve(question, k=None):
    """Return the k best chunks, each with a 'score' between 0 and 1 (higher is closer)."""
    if k is None:
        k = config.TOP_K
    index = load_index()
    q_vec = ollama_client.embed(["search_query: " + question])[0]
    scored = []
    for chunk in index:
        item = {key: chunk[key] for key in chunk if key != "vector"}
        item["score"] = cosine(q_vec, chunk["vector"])
        scored.append(item)
    scored.sort(key=lambda c: c["score"], reverse=True)
    return scored[:k]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "my wifi does not work"
    for c in retrieve(question):
        print(round(c["score"], 3), c["id"], "-", c["title"])
