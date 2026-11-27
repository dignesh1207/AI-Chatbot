# Step: check the training files before you spend time training.
# Run from the project folder:   python training/check_data.py
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BAD_PHRASES = ["send me your password", "tell me your password", "give me your password",
               "enter your password here", "share your mfa code with me"]


def check_file(name):
    path = os.path.join(HERE, "data", name)
    problems = 0
    seen = set()
    count = 0
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, start=1):
            count += 1
            try:
                row = json.loads(line)
                roles = [m["role"] for m in row["messages"]]
            except Exception:
                print(name, "line", number, ": not valid JSON in the expected format")
                problems += 1
                continue
            if roles != ["system", "user", "assistant"]:
                print(name, "line", number, ": roles should be system, user, assistant but are", roles)
                problems += 1
            answer = row["messages"][2]["content"].strip()
            if not answer:
                print(name, "line", number, ": empty answer")
                problems += 1
            if len(answer.split()) > 120:
                print(name, "line", number, ": answer is longer than 120 words (keep answers short)")
                problems += 1
            for phrase in BAD_PHRASES:
                if phrase in answer.lower():
                    print(name, "line", number, ": answer asks for a secret:", phrase)
                    problems += 1
            key = row["messages"][1]["content"]
            if key in seen:
                print(name, "line", number, ": duplicate question and articles")
                problems += 1
            seen.add(key)
    print(name + ":", count, "examples,", problems, "problems")
    return problems


if __name__ == "__main__":
    total = check_file("train.jsonl") + check_file("valid.jsonl")
    print("OK to train." if total == 0 else "Fix the problems above, then run make_data.py again.")
