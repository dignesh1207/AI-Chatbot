# Find the article chunks that best match a question, and decide if it is in scope.
# Try it:   python rag/retrieve.py "my wifi does not work"
#
# Hybrid search: two rankings are combined with reciprocal rank fusion (RRF).
#   - embeddings (cosine): finds chunks with the same meaning ("can't get online" ~ "connect to Wi-Fi")
#   - BM25 (word matching): finds exact names the embeddings can miss ("eduroam", "UWinID")
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client

RRF_K = 60       # RRF score of a chunk = sum of 1 / (RRF_K + rank) over both rankings
BM25_K1 = 1.5    # how quickly repeating a word stops adding to the BM25 score
BM25_B = 0.75    # how much long chunks are penalised

STOP_WORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "at", "for", "with", "from", "by", "as",
    "is", "are", "was", "be", "it", "this", "that", "i", "my", "me", "you", "your", "we", "our",
    "do", "does", "did", "how", "what", "can", "will", "if", "not", "no", "so", "but",
}

_index = None
_bm25 = None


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


# ---------- BM25 (word matching) ----------

def tokenize(text):
    """Lowercase words without stop words. "Wi-Fi" and "wi fi" both become "wifi"."""
    text = re.sub(r"\bwi[\s-]?fi\b", "wifi", text.lower())
    return [w for w in re.findall(r"[a-z0-9]+", text) if w not in STOP_WORDS]


def load_bm25():
    """Word counts per chunk, built once from the index."""
    global _bm25
    if _bm25 is None:
        docs = []
        doc_freq = {}
        for chunk in load_index():
            counts = {}
            for w in tokenize(chunk["title"] + "\n" + chunk["text"]):
                counts[w] = counts.get(w, 0) + 1
            docs.append({"counts": counts, "length": sum(counts.values())})
            for w in counts:
                doc_freq[w] = doc_freq.get(w, 0) + 1
        avg_length = sum(d["length"] for d in docs) / max(len(docs), 1)
        _bm25 = {"docs": docs, "doc_freq": doc_freq, "avg_length": avg_length or 1.0}
    return _bm25


def bm25_scores(question):
    """One BM25 score per chunk, in index order (0 = no shared words)."""
    bm = load_bm25()
    n = len(bm["docs"])
    scores = []
    for doc in bm["docs"]:
        score = 0.0
        for w in set(tokenize(question)):
            tf = doc["counts"].get(w, 0)
            if tf == 0:
                continue
            df = bm["doc_freq"][w]
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            norm = BM25_K1 * (1 - BM25_B + BM25_B * doc["length"] / bm["avg_length"])
            score += idf * tf * (BM25_K1 + 1) / (tf + norm)
        scores.append(score)
    return scores


# ---------- hybrid search ----------

def retrieve(question, k=None, hybrid=True, files=None, exclude=None, topic=None):
    """Return the k best chunks.

    Each chunk has:
      score        cosine similarity (higher = closer in meaning)
      bm25         word-matching score (0 = no shared words)
      rrf          fused rank score used for the order
      scope_score  best cosine over the WHOLE index, used by in_scope()
    hybrid=False ranks by cosine only (used to compare in rag/measure.py).
    files: optional list of article names (e.g. ["wifi_connect"]); only their chunks are returned.
    exclude: optional list of article names whose chunks are never returned.
    topic: optional topic (printing, wifi, brightspace, account); only articles whose name starts with it.
    """
    if k is None:
        k = config.TOP_K
    q_vec = ollama_client.embed(["search_query: " + question])[0]
    index = load_index()
    words = bm25_scores(question)

    scored = []
    for chunk, bm in zip(index, words):
        item = {key: chunk[key] for key in chunk if key != "vector"}
        item["score"] = cosine(q_vec, chunk["vector"])
        item["bm25"] = bm
        item["rrf"] = 0.0
        scored.append(item)

    by_cosine = sorted(scored, key=lambda c: c["score"], reverse=True)
    for rank, item in enumerate(by_cosine, start=1):
        item["rrf"] += 1.0 / (RRF_K + rank)
    if hybrid:
        # chunks that share no word with the question get nothing from BM25
        by_words = sorted((c for c in scored if c["bm25"] > 0), key=lambda c: c["bm25"], reverse=True)
        for rank, item in enumerate(by_words, start=1):
            item["rrf"] += 1.0 / (RRF_K + rank)

    best_cosine = by_cosine[0]["score"] if by_cosine else 0.0
    for item in scored:
        item["scope_score"] = best_cosine

    if files:
        scored = [c for c in scored if c["file"].replace(".txt", "") in files]
    if exclude:
        scored = [c for c in scored if c["file"].replace(".txt", "") not in exclude]
    if topic:
        scored = [c for c in scored if c["file"].startswith(topic + "_")]
    scored.sort(key=lambda c: c["rrf"], reverse=True)
    return scored[:k]


def in_scope(chunks):
    """True if the question is similar enough to one of our articles.

    Uses the best cosine over the whole index, so a chunk that BM25 pushed out
    of the top k cannot make a good question look out of scope.
    """
    return len(chunks) > 0 and max(c.get("scope_score", c["score"]) for c in chunks) >= config.MIN_SCORE


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "my wifi does not work"
    found = retrieve(question)
    print("cosine  bm25    rrf     chunk")
    for c in found:
        print(str(round(c["score"], 3)).ljust(8) + str(round(c["bm25"], 2)).ljust(8)
              + str(round(c["rrf"], 4)).ljust(8) + c["id"] + " - " + c["title"])
    print("in scope:", in_scope(found), "(best cosine =", round(found[0]["scope_score"], 3) if found else 0,
          ", MIN_SCORE =", config.MIN_SCORE, ")")
