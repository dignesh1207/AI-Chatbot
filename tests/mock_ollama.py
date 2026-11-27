# A fake Ollama server so we can test the project without a real model.
# Run:  python tests/mock_ollama.py     (listens on port 11434)
# It fakes /api/tags, /api/embed and /api/chat.
import hashlib
import json
import re

from flask import Flask, Response, jsonify, request

app = Flask(__name__)
DIM = 256
STOP = {"the", "a", "an", "to", "my", "i", "is", "do", "how", "on", "and", "of", "in", "it", "for", "can", "me", "you"}


def vec(text):
    text = re.sub(r"^search_(document|query):\s*", "", text.lower())
    v = [0.0] * DIM
    for w in re.findall(r"[a-z0-9]+", text):
        if w in STOP:
            continue
        h = int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM
        v[h] += 1.0
    return v


@app.route("/api/tags")
def tags():
    return jsonify({"models": [{"name": "llama3.2:3b"}, {"name": "it-helpdesk:latest"}, {"name": "nomic-embed-text:latest"}]})


@app.route("/api/embed", methods=["POST"])
def embed():
    data = request.get_json()
    items = data["input"]
    if isinstance(items, str):
        items = [items]
    return jsonify({"embeddings": [vec(t) for t in items]})


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    last = data["messages"][-1]["content"]
    reply = "Mock answer. Step 1: open settings. Step 2: reset your password at the portal. If it still fails, contact the Help Desk. (" + str(len(last)) + " chars)"

    def gen():
        for word in reply.split(" "):
            yield json.dumps({"message": {"role": "assistant", "content": word + " "}, "done": False}) + "\n"
        yield json.dumps({"message": {"role": "assistant", "content": ""}, "done": True}) + "\n"

    return Response(gen(), mimetype="application/x-ndjson")


if __name__ == "__main__":
    app.run(port=11434)
