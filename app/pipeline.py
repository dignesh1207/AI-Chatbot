# The whole chatbot in one place. Each message goes through these steps:
#   guard -> router -> search -> scope check -> model (JSON schema) -> reply
# The reply always has the same shape (the "JSON contract"):
#   {"kind": ..., "answer": ..., "references": [{"id", "title", "url"}], "follow_up": ...}
# kind is one of: rag, small_talk, out_of_scope, safety, plain
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client, prompt
from app import guard, router
from rag import retrieve as rag


def fixed(kind, text, follow_up=""):
    return {"kind": kind, "answer": text, "references": [], "follow_up": follow_up}


STEP_NUMBER = re.compile(r"(?:^|(?<=\s))(\d{1,2})[.)]\s+")


def format_steps(text):
    """Put each numbered step on its own line. The model often writes "... steps: 1. Go to ... 2. Click ...".
    Only a run of numbers counting up from 1 (1, 2, 3 ...) counts, so prices like "$0.10" or
    "Windows 10." are left alone."""
    starts, expected = [], 1
    for m in STEP_NUMBER.finditer(text):
        n = int(m.group(1))
        if n == expected or (n == 1 and expected > 2):   # the next step, or a second list starting at 1
            starts.append(m.start())
            expected = n + 1
    if len(starts) < 2:
        return text
    pieces = [text[:starts[0]]] + [text[a:b] for a, b in zip(starts, starts[1:] + [len(text)])]
    lines = []
    for p in pieces:
        p = p.strip().rstrip(",;").strip()
        # "2. Enter your email. In residence:" -> the heading of the next list goes on its own line
        step, dot, heading = p.rpartition(". ")
        if p.endswith(":") and dot and step and p[:1].isdigit():
            lines += [step + ".", heading]
        elif p:
            lines.append(p)
    return "\n".join(split_settings(line) for line in lines)


SETTING = re.compile(r"(?:[:,]\s+)(?=[A-Z][\w ()/-]{1,40}:\s)")


def split_settings(line):
    """A step that lists settings ("EAP method: PEAP, Phase 2 authentication: MSCHAPV2, Domain: ...")
    gets one setting per line. Needs at least 3 settings, so a normal sentence with one colon is left alone."""
    if len(SETTING.findall(line)) < 3:
        return line
    head, *settings = SETTING.split(line)
    return head.rstrip(":") + ":" + "".join("\n   - " + x.strip().rstrip(".") for x in settings)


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
    if len(question.split()) >= 6 or not router.is_follow_up(question):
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
    if menu and menu.startswith(router.SUBMENU):      # the option opens another menu (Leddy -> how to print)
        reply = fixed("small_talk", router.CLARIFY_REPLIES[menu[len(router.SUBMENU):]], router.MENU_FOLLOW_UP)
        reply["stats"] = {"prompt_tokens": 0, "output_tokens": 0, "seconds": time.time() - start}
        return reply
    question = menu or question
    # multi-turn: a short follow-up is searched with the previous user message
    # (not for menu answers; the model still gets the question unchanged)
    search = question if menu else search_text(question, history)

    # a follow-up stays in the topic of the conversation ("it still doesn't work" after a Wi-Fi question
    # searches only the Wi-Fi articles); if both messages name different topics, nothing is limited
    topics = router.topics_in(search) if search != question else set()
    topic = topics.pop() if len(topics) == 1 else None

    files = router.OPTION_ARTICLES.get(question)      # 3. search (a menu option uses only its own articles)
    chunks = rag.retrieve(search, files=files, exclude=None if files else router.excluded_articles(search),
                          topic=topic)
    # 4. scope check (a message that names one of our topics, like "wifi", is always in scope)
    if not rag.in_scope(chunks) and not router.mentions_topic(search):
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
    # the model sometimes ends its answer with the follow-up line ("Is there anything else ...?");
    # drop it, since follow_up is shown separately and the "?" would look like a clarifying question
    text = re.sub(r"\s*(is there )?anything else (i can|can i) help( you)? with\??\s*$", "", text, flags=re.I).strip() or text
    # it also sometimes writes article ids ("[account_password_forgot]") or a "References: ..." list into the answer;
    # the page shows the sources itself
    text = re.sub(r"\s*\[(?:in )?(?:the )?(?:article )?[a-z0-9]+(?:_[a-z0-9]+)+\]", "", text, flags=re.I).strip() or text
    text = re.split(r"\n\s*(?:references|sources)\s*:", text, maxsplit=1, flags=re.I)[0].strip() or text
    # ... or its follow-up question ("... Follow up: Is there anything else ...?"), which is shown separately
    text = re.split(r"\s+follow[ -]?up\s*:", text, maxsplit=1, flags=re.I)[0].strip() or text
    text = format_steps(text)
    # "I don't have that information" (but not "if you do not have a student card")
    no_info = any(p in text.lower() for p in ("don't have that information", "do not have that information",
                                               "don't have information", "do not have information",
                                               "don't have any information", "do not have any information"))
    if not refs and not failed and not text.endswith("?") and not no_info:
        top = max(chunks, key=lambda c: c["score"])
        refs.append(sent[prompt.article_id(top)])

    reply = {
        "kind": "rag",
        "answer": text,
        "references": refs,
        "follow_up": str(data.get("follow_up", "")).strip() or prompt.DEFAULT_FOLLOW_UP,
        "stats": stats,
    }
    return reply
