# Step: turn the seed examples into the training files.
# Run from the project folder:   python training/make_data.py
#
# Reads:   training/seed_examples.json
#          training/team_seeds/*.json      (one file per team member, same format)
# Writes:  training/data/train.jsonl and training/data/valid.jsonl
import glob
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, prompt
from rag.build_index import read_article, make_chunks

HERE = os.path.dirname(os.path.abspath(__file__))
VARIANTS_PER_SEED = 1      # extra versions of each training question (different wording)


def chunks_for(filename):
    """Load the article chunks for one file in rag/knowledge/."""
    path = os.path.join(config.KNOWLEDGE_DIR, filename)
    title, source, paragraphs = read_article(path)
    return make_chunks(filename, title, source, paragraphs)


def reword(question):
    """Return a few different ways a user might type the same question."""
    q = question.strip()
    plain = q.lower().rstrip("?.!")
    lowered = q[0].lower() + q[1:]
    options = [
        plain,
        "hi, " + lowered,
        "urgent: " + lowered,
        q.rstrip("?.!") + " please help",
        "quick question - " + lowered,
    ]
    return [o for o in options if o != q]      # drop any that match the original


def make_example(question, articles, answer):
    chunks = []
    for name in articles:
        chunks.extend(chunks_for(name))
    return {"messages": [
        {"role": "system", "content": prompt.SYSTEM_PROMPT},
        {"role": "user", "content": prompt.build_user_message(question, chunks)},
        {"role": "assistant", "content": answer},
    ]}


def load_seeds():
    files = [os.path.join(HERE, "seed_examples.json")]
    files += sorted(glob.glob(os.path.join(HERE, "team_seeds", "*.json")))
    seeds = []
    for path in files:
        with open(path, encoding="utf-8") as f:
            items = json.load(f)
        for item in items:
            item["from_file"] = os.path.basename(path)
        seeds.extend(items)
        print("Loaded", len(items), "seeds from", os.path.basename(path))
    return seeds


def main():
    random.seed(42)
    seeds = load_seeds()

    # keep only seeds whose article files exist
    usable = []
    for s in seeds:
        missing = [a for a in s["articles"] if not os.path.exists(os.path.join(config.KNOWLEDGE_DIR, a))]
        if missing:
            print("Skipping a seed (missing article file:", missing[0] + "):", s["question"][:50])
        else:
            usable.append(s)

    random.shuffle(usable)
    n_valid = max(3, len(usable) // 10)
    valid_seeds = usable[:n_valid]
    train_seeds = usable[n_valid:]

    train = []
    for s in train_seeds:
        train.append(make_example(s["question"], s["articles"], s["answer"]))
        for q in random.sample(reword(s["question"]), VARIANTS_PER_SEED):
            train.append(make_example(q, s["articles"], s["answer"]))
    valid = [make_example(s["question"], s["articles"], s["answer"]) for s in valid_seeds]
    random.shuffle(train)

    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for name, rows in (("train.jsonl", train), ("valid.jsonl", valid)):
        with open(os.path.join(HERE, "data", name), "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("Seeds used:", len(usable), "| train examples:", len(train), "| valid examples:", len(valid))


if __name__ == "__main__":
    main()
