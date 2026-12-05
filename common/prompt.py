# The rules the model follows, the JSON shape it must answer in,
# and how the help articles are put into the message.
from common import config

SYSTEM_PROMPT = """You are the Tier 1 IT Help Desk assistant for a university.
You only help with these topics: """ + ", ".join(config.TOPICS) + """.

Rules:
1. Use ONLY the help articles given in the message for facts (names of services, settings, links, contact details).
2. Be brief and friendly. Give numbered steps, at most 5, one action per step.
   If the article gives several ways (Option 1, Option 2, Option 3), start with "There are N ways to do this:" and list every option in one short line each. Do not give only the first option.
3. If the question does not say which service it is about or what is going wrong (for example "it doesnt work"), do not guess and do not give steps. Reply only with ONE short question asking what they are trying to do.
4. If the articles do not answer the question, say you do not have that information and suggest contacting the IT Help Desk.
5. Never ask for a password, PIN or MFA code, and tell users never to share them.
6. Put the id of every article you used in "references". Use only ids from the articles given.
7. Answer in JSON with three fields: "answer" (your reply), "references" (list of article ids) and "follow_up" (one short line such as "Is there anything else I can help you with?")."""

# The JSON shape the model must return (Ollama's "format" field).
REPLY_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "references": {"type": "array", "items": {"type": "string"}},
        "follow_up": {"type": "string"},
    },
    "required": ["answer", "references", "follow_up"],
}

DEFAULT_FOLLOW_UP = "Is there anything else I can help you with?"


def article_id(chunk):
    """Readable id of an article: its file name without .txt, e.g. wifi_eduroam."""
    return chunk["file"].replace(".txt", "")


def build_user_message(question, chunks):
    """Put the help articles (each labelled with its id) and the question into one message."""
    parts = []
    for c in chunks:
        parts.append("[" + article_id(c) + "] " + c["title"] + "\n" + c["text"])
    return "Help articles:\n" + "\n\n".join(parts) + "\n\nUser question: " + question
