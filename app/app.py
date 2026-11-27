# The web app.   Run from the project folder:   python app/app.py
# Then open http://127.0.0.1:5000
import json
import os
import sys
import time
from urllib.parse import quote

import requests
from flask import Flask, Response, jsonify, request, send_from_directory, stream_with_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client
from app import pipeline

app = Flask(__name__, static_folder="static")

recent = {}   # ip address -> times of its recent messages (simple rate limit)


def too_many_requests(ip):
    now = time.time()
    times = [t for t in recent.get(ip, []) if now - t < 60]
    times.append(now)
    recent[ip] = times
    return len(times) > config.MAX_MESSAGES_PER_MINUTE


@app.route("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/health")
def health():
    return jsonify({"ok": True, "model": config.CHAT_MODEL})


@app.route("/chat", methods=["POST"])
def chat():
    if config.INVITE_CODE and request.headers.get("X-Invite") != config.INVITE_CODE:
        return Response("Wrong or missing invite code.", status=401)
    if too_many_requests(request.remote_addr):
        return Response("Too many messages. Please wait a minute.", status=429)

    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()[:1000]
    history = data.get("history", [])
    if not question:
        return Response("Please type a question.", status=400)
    if not isinstance(history, list):
        history = []

    try:
        plan = pipeline.prepare(question, history)
    except requests.exceptions.RequestException:
        return Response("Cannot reach Ollama. Is it running?", status=503)
    except FileNotFoundError:
        return Response("The search index is missing. Run: python rag/build_index.py", status=500)

    headers = {
        "X-Kind": plan["kind"],
        "X-Sources": quote(json.dumps(plan["sources"])),
        "Cache-Control": "no-cache",
    }
    if "fixed" in plan:
        return Response(plan["fixed"], mimetype="text/plain", headers=headers)

    def generate():
        try:
            for piece in ollama_client.chat_stream(config.CHAT_MODEL, plan["messages"]):
                yield piece
        except requests.exceptions.RequestException:
            yield "\n[Cannot reach Ollama or the model '" + config.CHAT_MODEL + "' is not installed.]"

    return Response(stream_with_context(generate()), mimetype="text/plain", headers=headers)


if __name__ == "__main__":
    print("Using model:", config.CHAT_MODEL)
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
