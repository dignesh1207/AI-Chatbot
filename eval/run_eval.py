# Compare the plain model with our full bot on the test questions.
# Run from the project folder:   python eval/run_eval.py          (add --limit 5 for a quick try)
# Writes eval/results.csv and prints a summary.
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import pipeline
from rag import retrieve as rag

HERE = os.path.dirname(os.path.abspath(__file__))


def words_ok(test, text):
    """Every must_include group needs at least one of its words in the answer."""
    text = text.lower()
    return all(any(w.lower() in text for w in group) for group in test["must_include"])


def main():
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    with open(os.path.join(HERE, "test_prompts.json"), encoding="utf-8") as f:
        tests = json.load(f)[:limit]

    # how often is the right article in the top results?
    with_article = [t for t in tests if t["expected_article"]]
    hits = sum(1 for t in with_article
               if t["expected_article"] + ".txt" in [c["file"] for c in rag.retrieve(t["question"])])
    print("Retrieval hit rate:", hits, "/", len(with_article))

    rows = []
    for t in tests:
        for version in ("plain_model", "our_bot"):
            r = pipeline.answer(t["question"], plain=(version == "plain_model"))
            cited = [ref["id"] for ref in r["references"]]
            rows.append({
                "id": t["id"], "question": t["question"], "version": version, "kind": r["kind"],
                "kind_ok": r["kind"] == t["expected_kind"],
                "article_ok": (t["expected_article"] in cited) if t["expected_article"] else "",
                "words_ok": words_ok(t, r["answer"]),
                "prompt_tokens": r["stats"]["prompt_tokens"], "output_tokens": r["stats"]["output_tokens"],
                "seconds": round(r["stats"]["seconds"], 2), "answer": r["answer"],
            })
            print(t["id"], version, r["kind"])

    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print()
    print("version       kind ok   article ok   words ok   avg seconds")
    for version in ("plain_model", "our_bot"):
        mine = [r for r in rows if r["version"] == version]
        art = [r for r in mine if r["article_ok"] != ""]
        print(version.ljust(13),
              (str(sum(r["kind_ok"] for r in mine)) + "/" + str(len(mine))).ljust(9),
              (str(sum(r["article_ok"] for r in art)) + "/" + str(len(art))).ljust(12),
              (str(sum(r["words_ok"] for r in mine)) + "/" + str(len(mine))).ljust(10),
              round(sum(r["seconds"] for r in mine) / len(mine), 2))
    print("Details in eval/results.csv")


if __name__ == "__main__":
    main()
