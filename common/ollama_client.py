# Small helpers for talking to Ollama over HTTP.
import json

import requests

from common import config


def list_models():
    """Names of the models Ollama has installed."""
    r = requests.get(config.OLLAMA_URL + "/api/tags", timeout=10)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]


def model_exists(name):
    names = list_models()
    return name in names or (name + ":latest") in names


def embed(texts):
    """Turn a list of texts into a list of vectors."""
    r = requests.post(config.OLLAMA_URL + "/api/embed",
                      json={"model": config.EMBED_MODEL, "input": texts}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"]


def chat(model, messages, schema=None, temperature=None):
    """Send a chat and wait for the whole reply (no streaming).

    If `schema` is given, Ollama forces the reply to follow that JSON schema.
    Returns (reply_text, stats). stats has the token counts and time Ollama reports.
    """
    if temperature is None:
        temperature = config.TEMPERATURE
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature, "num_ctx": config.NUM_CTX},
    }
    if schema is not None:
        payload["format"] = schema
    r = requests.post(config.OLLAMA_URL + "/api/chat", json=payload, timeout=300)
    r.raise_for_status()
    data = r.json()
    stats = {
        "prompt_tokens": data.get("prompt_eval_count", 0),
        "output_tokens": data.get("eval_count", 0),
        "seconds": data.get("total_duration", 0) / 1e9,
    }
    return data.get("message", {}).get("content", ""), stats


def chat_json(model, messages, schema, temperature=None):
    """Like chat(), but returns the reply as a Python dict (None if it is not valid JSON)."""
    text, stats = chat(model, messages, schema, temperature)
    try:
        return json.loads(text), stats
    except json.JSONDecodeError:
        return None, stats
