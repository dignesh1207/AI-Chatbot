# Decides which messages get a fixed reply instead of going to the model.
# Every function returns a reply string, or None to let the message continue.
import re

from common import config


def words_of(message):
    """Lowercase words without punctuation, e.g. "Thanks!!" -> ["thanks"]. Keeps wi-fi, sign-in, won't."""
    return re.findall(r"[a-z0-9]+(?:['-][a-z0-9]+)*", message.lower())


# ---------- history ----------

DELETE_PATTERN = re.compile(r"\b(delete|deleting|clear|clearing|erase|erasing|forget|remove|removing)\b")
CHAT_PATTERN = re.compile(r"\b(chat|chats|history|conversation|conversations)\b")

HISTORY_REPLY = ("I can't delete our chat myself, but you can: click the \"Clear chat\" button below the chat. "
                 "Your chat is only saved in this browser, and it is removed automatically after 24 hours.")


def history_reply(message):
    """If the user asks to delete/clear/forget their chat, explain the Clear chat button."""
    text = " ".join(words_of(message))
    if "browser" in text:                  # "clear my browser history" is a different question
        return None
    if DELETE_PATTERN.search(text) and CHAT_PATTERN.search(text):
        return HISTORY_REPLY
    return None


# ---------- small talk ----------

GREETINGS = ["good morning", "good afternoon", "good evening", "hello", "hey", "hi"]
THANKS = ["thank you", "thanks", "thx", "ty"]
GOODBYES = ["goodbye", "see you", "bye"]

# Extra words that can come with small talk ("thanks so much", "hi there", "bye for now")
SMALL_TALK_FILLER = {"there", "so", "much", "a", "lot", "again", "very", "all", "for", "the", "your",
                     "help", "now", "later", "soon", "everyone"}

SMALL_TALK_REPLIES = {
    "greeting": "Hi! I'm the IT Help Desk assistant. What IT question can I help you with? "
                "I can help with " + ", ".join(config.TOPICS).lower() + ".",
    "thanks": "You're welcome! Let me know if you have any other IT questions.",
    "bye": "Goodbye! Come back any time you need IT help.",
}


def small_talk_reply(message):
    """Short greetings, thanks or goodbyes ("hi", "thanks!", "bye") get a friendly fixed reply."""
    words = words_of(message)
    if not words or len(words) > 4:
        return None
    text = " " + " ".join(words) + " "
    found = None
    # goodbye first, so "thanks, bye" gets the goodbye reply
    for kind, phrases in (("bye", GOODBYES), ("thanks", THANKS), ("greeting", GREETINGS)):
        for phrase in phrases:
            if " " + phrase + " " in text:
                text = text.replace(" " + phrase + " ", " ")
                found = found or kind
    if found is None:
        return None
    # anything left over must be filler, otherwise it is a real question ("thanks, how do I print?")
    if all(w in SMALL_TALK_FILLER for w in text.split()):
        return SMALL_TALK_REPLIES[found]
    return None


# ---------- clarify ----------

TOPIC_WORDS = {
    "printing": {"print", "printing", "printer", "printers"},
    "wifi": {"wifi", "wi-fi", "wireless"},
    "scanning": {"scan", "scanning", "scanner", "copy", "copying", "copies", "copier", "photocopy"},
    "account": {"account", "sign", "sign-in", "signin", "login", "log-in", "password", "passwords"},
}

# Words that add no detail ("I need help with ...", "printer problem please")
CLARIFY_FILLER = {"i", "i'm", "need", "needs", "help", "with", "me", "my", "please", "a", "an", "the", "and",
                  "for", "some", "about", "question", "questions", "issue", "issues", "problem", "problems",
                  "trouble", "having", "have", "can", "you", "hi", "hello", "hey", "in", "on", "to"}

CLARIFY_REPLIES = {
    "printing": "Sure, I can help with printing. Which of these fits best?\n"
                "1. Printing from a lab computer\n"
                "2. Printing from your own laptop\n"
                "3. A print job that won't come out",
    "wifi": "Sure, I can help with Wi-Fi. Which of these fits best?\n"
            "1. Connecting a new device\n"
            "2. The Wi-Fi keeps disconnecting\n"
            "3. You can't sign in to the Wi-Fi",
    "scanning": "Sure, I can help with scanning and copying. Which of these fits best?\n"
                "1. Scanning a document to your email\n"
                "2. Making copies\n"
                "3. An error on the scanner",
    "account": "Sure, I can help with your account. Which of these fits best?\n"
               "1. You forgot your password\n"
               "2. Your account is locked\n"
               "3. MFA or a new phone",
}


def clarify_reply(message):
    """A message that names only a topic ("I need help with printing") gets one question with options."""
    words = [w for w in words_of(message) if w not in CLARIFY_FILLER]
    if not words or len(words) > 4:
        return None
    topics = set()
    for w in words:
        topic = None
        for name, topic_words in TOPIC_WORDS.items():
            if w in topic_words:
                topic = name
        if topic is None:          # a word that is not a topic word = the user gave details
            return None
        topics.add(topic)
    if len(topics) == 1:           # two topics at once ("printing and wifi"): let the model handle it
        return CLARIFY_REPLIES[topics.pop()]
    return None


def out_of_scope_reply():
    """Reply for questions outside our topics."""
    return ("Sorry, I can only help with these topics: " + ", ".join(config.TOPICS)
            + ". For anything else, please contact the IT Help Desk.")
