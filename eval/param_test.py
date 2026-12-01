# Parameter experiment: change one setting at a time and measure tokens, time and answer quality.
# Run from the project folder:   python eval/param_test.py          (add --limit 2 for a quick try)
#
# Uses the first 8 "rag" questions from eval/test_prompts.json. Every other setting stays at its default.
#   - temperature: 0, 0.3, 1.0
#   - articles sent (config.TOP_K): 1, 3, 5
#   - history sent: 0, 6, 12 earlier messages
#   - model: config.CHAT_MODEL vs llama3.2:1b (skipped if it is not installed)
# Writes eval/param_results.csv and prints one small table per setting.
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client
from app import pipeline

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER_MODEL = "llama3.2:1b"

# A made-up earlier conversation about IT (user and assistant take turns).
FAKE_CHAT = [
    ("user", "hi, my laptop won't connect to the wifi"),
    ("assistant", "Sorry to hear that. Are you trying to connect to the campus Wi-Fi or another network?"),
    ("user", "the campus one"),
    ("assistant", "Open your Wi-Fi settings, forget the campus network and connect again with your university username and password."),
    ("user", "ok that worked, thanks"),
    ("assistant", "Great! Is there anything else I can help you with?"),
    ("user", "yes, I also need to print my assignment"),
    ("assistant", "Sure. Are you printing from a lab computer or from your own laptop?"),
    ("user", "from my own laptop"),
    ("assistant", "Send the file to the student print queue, then release it at any printer with your student card."),
    ("user", "can I scan something at the same printer?"),
    ("assistant", "Yes. Choose the scan option on the printer screen and the scan will be emailed to you."),
]


def make_history(length):
    """The first `length` messages of the made-up chat, in the format the page sends."""
    return [{"role": role, "content": text} for role, text in FAKE_CHAT[:length]]


def run(setting, value, questions, rows, **options):
    """Ask every question with the given options and add one row per answer."""
    for t in questions:
        r = pipeline.answer(t["question"], **options)
        rows.append({
            "setting": setting, "value": value, "question": t["question"], "kind": r["kind"],
            "prompt_tokens": r["stats"]["prompt_tokens"], "output_tokens": r["stats"]["output_tokens"],
            "seconds": round(r["stats"]["seconds"], 2), "answer": r["answer"],
        })
        print(setting, "=", value, "|", r["kind"], "|", t["question"])


def print_table(setting, rows):
    mine = [r for r in rows if r["setting"] == setting]
    if not mine:
        return
    print()
    print(setting)
    print("value          avg input tokens   avg output tokens   avg seconds")
    values = []
    for r in mine:
        if r["value"] not in values:
            values.append(r["value"])
    for value in values:
        group = [r for r in mine if r["value"] == value]
        print(str(value).ljust(14),
              str(round(sum(r["prompt_tokens"] for r in group) / len(group))).ljust(18),
              str(round(sum(r["output_tokens"] for r in group) / len(group))).ljust(19),
              round(sum(r["seconds"] for r in group) / len(group), 2))


def main():
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 8
    with open(os.path.join(HERE, "test_prompts.json"), encoding="utf-8") as f:
        tests = json.load(f)
    questions = [t for t in tests if t["expected_kind"] == "rag"][:8][:limit]
    print("Using", len(questions), "questions.")
    rows = []

    # 1. temperature
    for temperature in (0, 0.3, 1.0):
        run("temperature", temperature, questions, rows, temperature=temperature)

    # 2. how many article chunks the model gets
    old_top_k = config.TOP_K
    try:
        for top_k in (1, 3, 5):
            config.TOP_K = top_k
            run("top_k", top_k, questions, rows)
    finally:
        config.TOP_K = old_top_k

    # 3. how many earlier messages are sent (MAX_HISTORY raised so none are cut)
    old_max_history = config.MAX_HISTORY
    try:
        config.MAX_HISTORY = len(FAKE_CHAT)
        for length in (0, 6, 12):
            run("history", length, questions, rows, history=make_history(length))
    finally:
        config.MAX_HISTORY = old_max_history

    # 4. model size
    for model in (config.CHAT_MODEL, OTHER_MODEL):
        if not ollama_client.model_exists(model):
            print("Skipping model", model, "- not installed (ollama pull " + model + ")")
            continue
        run("model", model, questions, rows, model=model)

    with open(os.path.join(HERE, "param_results.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    for setting in ("temperature", "top_k", "history", "model"):
        print_table(setting, rows)
    print()
    print("Details in eval/param_results.csv")


if __name__ == "__main__":
    main()
