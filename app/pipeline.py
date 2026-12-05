# The whole chatbot in one place. Each message goes through these steps:
#   guard -> router -> search -> scope check -> model (JSON schema) -> reply
# The reply always has the same shape (the "JSON contract"):
#   {"kind": ..., "answer": ..., "references": [{"id", "title", "url"}], "follow_up": ...}
# kind is one of: rag, small_talk, out_of_scope, safety, plain
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client, prompt
from app import guard, router
from rag import retrieve as rag


def fixed(kind, text, follow_up=""):
    return {"kind": kind, "answer": text, "references": [], "follow_up": follow_up}


def clean_history(history):
    """Keep only the last MAX_HISTORY user/assistant messages (never accept 'system' from outside)."""
    result = []
    for turn in (history or [])[-config.MAX_HISTORY:]:
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant"):
            result.append({"role": turn["role"], "content": str(turn.get("content", ""))[:2000]})
    return result


def search_text(question, history):
    """Multi-turn: a short message like "it still doesn't work" is searched together with
    the previous user message, so the search still finds the right topic."""
    if len(question.split()) >= 6:
        return question
    for turn in reversed(clean_history(history)):
        if turn["role"] == "user":
            return turn["content"] + " " + question
    return question


def answer(question, history=None, model=None, temperature=None, plain=False):
    """Run one message through the bot. Returns the reply dict plus 'stats'.

    plain=True skips every step and asks the model directly (used by the evaluation).
    """
    start = time.time()
    model = model or config.CHAT_MODEL

    if plain:
        text, stats = ollama_client.chat(model, [{"role": "user", "content": question}], temperature=temperature)
        reply = fixed("plain", text)
        reply["stats"] = stats
        return reply

    reply = None
    hit = guard.check(question)                       # 1. safety
    if hit:
        reply = fixed("safety", hit["reply"])
    if reply is None:                                 # 2. router: fixed replies, no model
        for text, follow_up in ((router.history_reply(question), prompt.DEFAULT_FOLLOW_UP),
                                (router.small_talk_reply(question), prompt.DEFAULT_FOLLOW_UP),
                                (router.clarify_reply(question), router.MENU_FOLLOW_UP)):
            if text:
                reply = fixed("small_talk", text, follow_up)
                break
    if reply is not None:
        reply["stats"] = {"prompt_tokens": 0, "output_tokens": 0, "seconds": time.time() - start}
        return reply

    # an answer to a topic menu ("1", "the second one") becomes that option's full question
    menu = router.menu_choice(question, history)
    question = menu or question
    # multi-turn: a short follow-up is searched with the previous user message
    # (not for menu answers; the model still gets the question unchanged)
    search = question if menu else search_text(question, history)

    chunks = rag.retrieve(search, files=router.OPTION_ARTICLES.get(question))   # 3. search
    # 4. scope check (a message that names one of our topics, like "wifi", is always in scope)
    if not rag.in_scope(chunks) and not router.mentions_topic(question):
        reply = fixed("out_of_scope", router.out_of_scope_reply())
        reply["stats"] = {"prompt_tokens": 0, "output_tokens": 0, "seconds": time.time() - start}
        return reply

    messages = [{"role": "system", "content": prompt.SYSTEM_PROMPT}]   # 5. model
    messages += clean_history(history)
    messages.append({"role": "user", "content": prompt.build_user_message(question, chunks)})

    data, stats = ollama_client.chat_json(model, messages, prompt.REPLY_SCHEMA, temperature)
    if data is None:                                  # invalid JSON: try once more
        data, stats = ollama_client.chat_json(model, messages, prompt.REPLY_SCHEMA, temperature)
    failed = data is None
    if failed:
        data = {"answer": "Sorry, something went wrong. Please try again.", "references": [], "follow_up": ""}

    # 6. keep only references to articles we really sent, and add their title and link.
    #    An article that matched much worse than the best one is dropped (the model tends to cite everything).
    best = max(c["score"] for c in chunks)
    sent, close = {}, set()
    for c in chunks:
        sent[prompt.article_id(c)] = {"id": prompt.article_id(c), "title": c["title"], "url": c.get("source", "")}
        if c["score"] >= best - config.REF_MARGIN:
            close.add(prompt.article_id(c))
    refs = []
    for ref_id in data.get("references", []):
        if ref_id in close and sent[ref_id] not in refs:
            refs.append(sent[ref_id])

    # if the model cited nothing, cite the best search result
    # (but not when it asks a question, says it has no information, or the model failed)
    text = str(data.get("answer", "")).strip()
    no_info = "don't have" in text.lower() or "do not have" in text.lower()
    if not refs and not failed and not text.endswith("?") and not no_info:
        top = max(chunks, key=lambda c: c["score"])
        refs.append(sent[prompt.article_id(top)])

    reply = {
        "kind": "rag",
        "answer": str(data.get("answer", "")).strip(),
        "references": refs,
        "follow_up": str(data.get("follow_up", "")).strip() or prompt.DEFAULT_FOLLOW_UP,
        "stats": stats,
    }
    return reply
