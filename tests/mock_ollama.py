# A fake Ollama server, so the project can be tested without a real model.
# Run:  python tests/mock_ollama.py      (listens on port 11434, like Ollama)
# Fakes /api/tags, /api/embed and /api/chat (with or without a JSON "format").
import hashlib
import json
import re

from flask import Flask, jsonify, request

app = Flask(__name__)
DIM = 256
STOP = {"the", "a", "an", "to", "my", "i", "is", "do", "how", "on", "and", "of", "in", "it", "for", "can", "me", "you"}


def vec(text):
    """Bag-of-words vector, so texts sharing words get a high cosine score."""
    text = re.sub(r"^search_(document|query):\s*", "", text.lower())
    v = [0.0] * DIM
    for w in re.findall(r"[a-z0-9]+", text):
        if w not in STOP:
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] += 1.0
    return v


@app.route("/api/tags")
def tags():
    return jsonify({"models": [{"name": "llama3.2:3b"}, {"name": "nomic-embed-text:latest"}]})


@app.route("/api/embed", methods=["POST"])
def embed():
    items = request.get_json()["input"]
    if isinstance(items, str):
        items = [items]
    return jsonify({"embeddings": [vec(t) for t in items]})


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    last = data["messages"][-1]["content"]
    if data.get("format"):
        ids = re.findall(r"^\[([A-Za-z0-9_\-]+)\]", last, flags=re.M)
        content = json.dumps({
            "answer": "Here is how to fix it:\n1. Open the settings.\n2. Try again.\nIf it still fails, contact the IT Help Desk.",
            "references": ids[:1] + ["made_up_article"],
            "follow_up": "Is there anything else I can help you with?",
        })
    else:
        content = "Plain mock answer about IT."
    prompt_tokens = sum(len(m["content"].split()) for m in data["messages"])
    return jsonify({"message": {"role": "assistant", "content": content}, "done": True,
                    "prompt_eval_count": prompt_tokens, "eval_count": len(content.split()),
                    "total_duration": 500000000})


if __name__ == "__main__":
    app.run(port=11434)
