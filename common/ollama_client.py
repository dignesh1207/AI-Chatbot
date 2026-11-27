# Small helpers for talking to Ollama over HTTP.
import json
import requests

from common import config


def list_models():
    """Return the names of the models Ollama has installed."""
    r = requests.get(config.OLLAMA_URL + "/api/tags", timeout=10)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]


def model_exists(name):
    names = list_models()
    # Ollama adds ":latest" when no tag is given
    return name in names or (name + ":latest") in names


def embed(texts):
    """Turn a list of texts into a list of vectors."""
    r = requests.post(
        config.OLLAMA_URL + "/api/embed",
        json={"model": config.EMBED_MODEL, "input": texts},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["embeddings"]


def chat_stream(model, messages, temperature=0.3):
    """Send a chat and yield the answer piece by piece."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {"temperature": temperature, "num_ctx": config.NUM_CTX},
    }
    with requests.post(config.OLLAMA_URL + "/api/chat", json=payload, stream=True, timeout=300) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:
                continue
            data = json.loads(line)
            piece = data.get("message", {}).get("content", "")
            if piece:
                yield piece
            if data.get("done"):
                break


def chat(model, messages, temperature=0.3):
    """Send a chat and return the whole answer as one string."""
    return "".join(chat_stream(model, messages, temperature))
