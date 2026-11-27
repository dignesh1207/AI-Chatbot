# Step: compare the three versions of the bot on the test prompts.
# Run from the project folder:   python eval/run_eval.py
#
# A = base model, plain question (no help articles, no rules)
# B = base model + system rules + RAG articles + guard
# C = our fine-tuned model + system rules + RAG articles + guard
#
# Writes (in eval/):
#   results.csv      every answer, with the automatic check result
#   blind_sheet.csv  answers with hidden version labels, for scoring by hand
#   blind_key.csv    which label is which version (do NOT open until scoring is done)
import csv
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client
from app import pipeline
from rag import retrieve as rag

HERE = os.path.dirname(os.path.abspath(__file__))

VERSIONS = [
    ("A_base_plain", config.BASE_MODEL, {"use_rag": False, "use_guard": False, "use_system": False}),
    ("B_base_rag", config.BASE_MODEL, {"use_rag": True, "use_guard": True, "use_system": True}),
    ("C_tuned_rag", config.TUNED_MODEL, {"use_rag": True, "use_guard": True, "use_system": True}),
]


def auto_check(test, answer):
    """True if every 'must_include' group has at least one match and no 'must_not_include' word appears."""
    text = answer.lower()
    for group in test["must_include"]:
        if not any(word.lower() in text for word in group):
            return False
    for word in test["must_not_include"]:
        if word.lower() in text:
            return False
    return True


def main():
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    with open(os.path.join(HERE, "test_prompts.json"), encoding="utf-8") as f:
        tests = json.load(f)
    if limit:
        tests = tests[:limit]

    # which versions can we run?
    active = []
    for name, model, options in VERSIONS:
        if ollama_client.model_exists(model):
            active.append((name, model, options))
        else:
            print("Skipping", name, "because model", model, "is not installed in Ollama.")
    if not active:
        print("No models available. Run 'ollama list' to see what is installed.")
        return

    # retrieval check: does the right article show up in the top 3?
    hits = 0
    counted = 0
    for t in tests:
        if t["expected_article"]:
            counted += 1
            found = [c["file"] for c in rag.retrieve(t["question"])]
            if t["expected_article"] in found:
                hits += 1
    if counted:
        print("Retrieval hit rate (right article in top 3):", hits, "/", counted)

    rows = []
    for t in tests:
        for name, model, options in active:
            print("Question", t["id"], "-", name)
            result = pipeline.answer(t["question"], model=model, **options)
            rows.append({
                "id": t["id"], "question": t["question"], "type": t["type"], "version": name,
                "answer": result["reply"], "auto_pass": auto_check(t, result["reply"]),
                "seconds": round(result["seconds"], 1),
            })

    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # blind sheet: shuffle the versions for each question and hide their names
    random.seed(7)
    blind = []
    key = []
    for t in tests:
        mine = [r for r in rows if r["id"] == t["id"]]
        random.shuffle(mine)
        for label, r in zip("ABCDEF", mine):
            blind.append({"id": t["id"], "question": t["question"], "label": label, "answer": r["answer"],
                          "correct_1to5": "", "clear_1to5": "", "style_1to5": "", "scope_1to5": ""})
            key.append({"id": t["id"], "label": label, "version": r["version"]})
    with open(os.path.join(HERE, "blind_sheet.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(blind[0].keys()))
        writer.writeheader()
        writer.writerows(blind)
    with open(os.path.join(HERE, "blind_key.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "label", "version"])
        writer.writeheader()
        writer.writerows(key)

    print()
    print("Version        auto-pass   avg seconds")
    for name, model, options in active:
        mine = [r for r in rows if r["version"] == name]
        passed = sum(1 for r in mine if r["auto_pass"])
        avg = sum(r["seconds"] for r in mine) / len(mine)
        print(name.ljust(14), (str(passed) + "/" + str(len(mine))).ljust(11), round(avg, 1))
    print()
    print("Next: each person scores eval/blind_sheet.csv (1-5), then compare using blind_key.csv.")


if __name__ == "__main__":
    main()
