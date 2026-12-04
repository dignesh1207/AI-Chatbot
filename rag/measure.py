# Measurements for the RAG part. Needs Ollama and the index (python rag/build_index.py).
# Run from the project folder:
#   python rag/measure.py              both parts
#   python rag/measure.py threshold    R3: scores of in-scope vs out-of-scope questions -> MIN_SCORE
#   python rag/measure.py hitrate      R4: how often the right article is in the top results
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config
from rag import retrieve as rag

TEST_FILE = os.path.join(config.ROOT, "eval", "test_prompts.json")

IN_SCOPE = [
    "How do I connect my laptop to eduroam?",
    "My phone won't connect to the campus Wi-Fi",
    "Which Wi-Fi network should I use in residence?",
    "eduroam keeps disconnecting",
    "The Wi-Fi asks me to trust a certificate",
    "How do I print from my own laptop?",
    "My print job is stuck in the queue",
    "Where can I release my print job?",
    "How much does printing cost?",
    "How do I scan a document to my email?",
    "How do I make photocopies in the library?",
    "The scanner says my email was not found",
    "I forgot my UWinID password",
    "How do I set up MFA on a new phone?",
    "My account is locked after too many sign-in attempts",
]

OUT_OF_SCOPE = [
    "What is the best laptop to buy for school?",
    "Who won the hockey game last night?",
    "How do I install Python on Windows?",
    "When is the add/drop deadline for courses?",
    "Can you write my essay about climate change?",
    "Where can I park on campus?",
    "How do I fix a cracked phone screen?",
    "What's the weather tomorrow?",
    "How do I apply for a student loan?",
    "Recommend a good movie to watch tonight",
]


def threshold():
    """R3: best cosine score of each question, and a MIN_SCORE between the two groups."""
    rows = []
    for group, questions in (("in scope", IN_SCOPE), ("out of scope", OUT_OF_SCOPE)):
        for q in questions:
            found = rag.retrieve(q)
            rows.append({"group": group, "question": q, "score": found[0]["scope_score"] if found else 0.0,
                         "top": found[0]["id"] if found else "-"})

    print("| Group | Question | Best score | Top chunk |")
    print("|---|---|---|---|")
    for r in sorted(rows, key=lambda r: r["score"], reverse=True):
        print("| " + r["group"] + " | " + r["question"] + " | " + str(round(r["score"], 3)) + " | " + r["top"] + " |")

    lowest_in = min(r["score"] for r in rows if r["group"] == "in scope")
    highest_out = max(r["score"] for r in rows if r["group"] == "out of scope")
    print()
    print("Lowest in-scope score:     ", round(lowest_in, 3))
    print("Highest out-of-scope score:", round(highest_out, 3))
    if lowest_in > highest_out:
        print("Suggested MIN_SCORE:       ", round((lowest_in + highest_out) / 2, 2),
              "(halfway; current is", config.MIN_SCORE, ")")
    else:
        wrong_in = sum(1 for r in rows if r["group"] == "in scope" and r["score"] < config.MIN_SCORE)
        wrong_out = sum(1 for r in rows if r["group"] == "out of scope" and r["score"] >= config.MIN_SCORE)
        print("The groups overlap, so no threshold separates them all. With MIN_SCORE =", config.MIN_SCORE, ":",
              wrong_in, "in-scope refused,", wrong_out, "out-of-scope let through.")


def hitrate():
    """R4: is the expected article in the top TOP_K? Hybrid vs cosine only."""
    with open(TEST_FILE, encoding="utf-8") as f:
        tests = [t for t in json.load(f) if t.get("expected_article")]
    known = {c["file"].replace(".txt", "") for c in rag.load_index()}

    totals = {"hybrid": 0, "cosine": 0}
    missing = []
    print("| Question | Expected | Hybrid rank | Cosine rank |")
    print("|---|---|---|---|")
    for t in tests:
        if t["expected_article"] not in known:
            missing.append(t["expected_article"])
        ranks = {}
        for mode in ("hybrid", "cosine"):
            files = [c["file"].replace(".txt", "") for c in rag.retrieve(t["question"], hybrid=(mode == "hybrid"))]
            ranks[mode] = files.index(t["expected_article"]) + 1 if t["expected_article"] in files else None
            if ranks[mode]:
                totals[mode] += 1
        print("| " + t["question"] + " | " + t["expected_article"] + " | "
              + str(ranks["hybrid"] or "miss") + " | " + str(ranks["cosine"] or "miss") + " |")

    print()
    print("Top-" + str(config.TOP_K) + " hit rate: hybrid", str(totals["hybrid"]) + "/" + str(len(tests)),
          "| cosine only", str(totals["cosine"]) + "/" + str(len(tests)))
    if missing:
        print("Not in the index (update eval/test_prompts.json):", ", ".join(sorted(set(missing))))


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "both"
    if part in ("threshold", "both"):
        threshold()
        print()
    if part in ("hitrate", "both"):
        hitrate()
