# The web app.   Run from the project folder:   python app/app.py
# Then open http://127.0.0.1:5000
import os
import sys
import threading
import time

import requests
from flask import Flask, jsonify, request, send_from_directory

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


def error(text, status):
    return jsonify({"kind": "error", "answer": text, "references": [], "follow_up": ""}), status


@app.route("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/health")
def health():
    """The page's status dot: "ok" is true only when Ollama answers too, so "Online" means the bot can reply."""
    try:
        ollama_ok = requests.get(config.OLLAMA_URL + "/api/tags", timeout=2).ok
    except requests.exceptions.RequestException:
        ollama_ok = False
    return jsonify({"ok": ollama_ok, "model": config.CHAT_MODEL, "topics": config.TOPICS})


@app.route("/chat", methods=["POST"])
def chat():
    if too_many_requests(request.remote_addr):
        return error("Too many messages. Please wait a minute.", 429)
    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()[:1000]
    if not question:
        return error("Please type a question.", 400)
    history = data.get("history", [])
    if not isinstance(history, list):
        history = []
    try:
        reply = pipeline.answer(question, history)
    except requests.exceptions.RequestException:
        return error("Cannot reach Ollama. Is it running?", 503)
    except FileNotFoundError:
        return error("The search index is missing. Run: python rag/build_index.py", 500)
    reply.pop("stats", None)
    return jsonify(reply)


if __name__ == "__main__":
    print("Using model:", config.CHAT_MODEL)
    try:
        ollama_client.warm_up(config.CHAT_MODEL)
        print("Models loaded. Preparing the menu answers in the background ...")
        threading.Thread(target=lambda: print(pipeline.prepare_menu_answers(), "menu answers ready."),
                         daemon=True).start()
    except requests.exceptions.RequestException:
        print("Could not reach Ollama yet; the first question will load the models.")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
