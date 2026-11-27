# The whole chatbot in one place: guard -> retrieve -> prompt -> model.
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client, prompt
from app import guard
from rag import retrieve as rag


def prepare(question, history=None, use_rag=True, use_guard=True, use_system=True):
    """Work out what to send to the model.

    Returns a dict. If 'fixed' is in it, send that text to the user and stop.
    Otherwise use 'messages' for the model and 'sources' to show the user.
    """
    if use_guard:
        hit = guard.check(question)
        if hit:
            return {"fixed": hit["reply"], "kind": hit["kind"], "sources": []}

    chunks = []
    if use_rag:
        found = rag.retrieve(question)
        chunks = [c for c in found if c["score"] >= config.MIN_SCORE]

    messages = []
    if use_system:
        messages.append({"role": "system", "content": prompt.SYSTEM_PROMPT})
        for turn in (history or [])[-config.MAX_HISTORY_TURNS:]:
            if turn.get("role") in ("user", "assistant"):      # never accept 'system' from outside
                messages.append({"role": turn["role"], "content": str(turn.get("content", ""))})
        messages.append({"role": "user", "content": prompt.build_user_message(question, chunks)})
    else:
        messages.append({"role": "user", "content": question})   # plain question, no help

    sources = []
    for c in chunks:
        sources.append({"title": c["title"], "source": c["source"], "score": round(c["score"], 2)})
    return {"messages": messages, "sources": sources, "kind": "model"}


def answer(question, history=None, model=None, use_rag=True, use_guard=True, use_system=True):
    """Run the full pipeline and return the finished answer (used by the evaluation)."""
    if model is None:
        model = config.CHAT_MODEL
    start = time.time()
    plan = prepare(question, history, use_rag, use_guard, use_system)
    if "fixed" in plan:
        return {"reply": plan["fixed"], "sources": [], "kind": plan["kind"], "seconds": time.time() - start}
    reply = ollama_client.chat(model, plan["messages"])
    return {"reply": reply, "sources": plan["sources"], "kind": "model", "seconds": time.time() - start}
