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
    "brightspace": {"brightspace", "d2l"},
    "account": {"account", "sign", "sign-in", "signin", "login", "log-in", "password", "passwords"},
}

# Words that add no detail ("I need help with ...", "printer problem please")
CLARIFY_FILLER = {"i", "i'm", "im", "am", "is", "are", "need", "needs", "help", "with", "me", "my", "please",
                  "a", "an", "the", "and", "for", "some", "about", "question", "questions", "issue", "issues",
                  "problem", "problems", "trouble", "having", "have", "getting", "facing", "experiencing",
                  "can", "you", "hi", "hello", "hey", "in", "on", "to"}

# Each topic's menu: (intro, [(option shown to the user, question used for the search, articles to use)],
# optional question to ask instead of "Which of these fits best?").
# The search question names the topic, so "1" after the Wi-Fi menu finds the Wi-Fi articles,
# and the article list stops a close-but-wrong article (like guest Wi-Fi) from mixing into the answer.
CLARIFY_MENUS = {
    "printing": ("printing", [
        ("Printing from a lab computer", "How do I print from a lab computer?", ["printing_instruction"]),
        ("Printing from your own laptop", "How do I print from my own laptop?", ["printing_instruction"]),
        ("A print job that won't come out", "My print job won't come out of the printer", ["printing_instruction"]),
    ]),
    "wifi": ("Wi-Fi", [
        # students, faculty/staff and guests each connect differently (see wifi_connect and wifi_guest)
        ("Student (eduroam, or uwinreslife in residence)",
         "I am a student. Which network do I use on campus (eduroam) and in residence (uwinreslife)? "
         "Give me the steps to connect my device and the username to use.",
         ["wifi_connect"]),
        ("Faculty or staff (uwinsecure)",
         "I am faculty or staff. How do I connect my device to the uwinsecure Wi-Fi, and what username do I use?",
         ["wifi_connect"]),
        ("Guest or visitor without a UWindsor account",
         "I am a guest visiting the university and I do not have a UWindsor account. "
         "How do I get on the Wi-Fi with the daily code?",
         ["wifi_guest"]),
    ], "Who are you connecting as?"),
    "brightspace": ("Brightspace", [
        ("You can't log in to Brightspace", "I can't log in to Brightspace",
         ["brightspace_login", "brightspace_signin_troubleshooting"]),
        ("A course is not showing up", "A course is not showing up in Brightspace", ["brightspace_student_faq"]),
        ("Quizzes or the Pulse app", "Help with quizzes or the Pulse app in Brightspace", ["brightspace_student_faq"]),
    ]),
    "account": ("your account", [
        ("You forgot your password", "I forgot my UWin account password", ["account_password_forgot"]),
        ("Your account is locked", "My UWin account is locked", ["account_password_forgot"]),
        ("MFA or a new phone", "Set up MFA or move it to a new phone",
         ["account_mfa_setup", "account_mfa_authenticator"]),
    ]),
}

# search question -> the articles it may use
OPTION_ARTICLES = {query: files for menu in CLARIFY_MENUS.values() for _, query, files in menu[1]}

MENU_FOLLOW_UP = "Reply with 1, 2 or 3, or describe your problem in your own words."

def _menu_text(intro, options, question="Which of these fits best?"):
    return ("Sure, I can help with " + intro + ". " + question + "\n"
            + "\n".join(str(i) + ". " + shown for i, (shown, _, _) in enumerate(options, start=1)))


CLARIFY_REPLIES = {topic: _menu_text(*menu) for topic, menu in CLARIFY_MENUS.items()}

# Ways to answer a menu by position: "2", "2.", "option 2", "the second one", "number two"
CHOICE_WORDS = {"1": 0, "one": 0, "first": 0, "2": 1, "two": 1, "second": 1, "3": 2, "three": 2, "third": 2}
CHOICE_FILLER = {"option", "number", "no", "the", "please", "i", "pick", "choose", "it's", "its", "is",
                 "live", "living", "work", "working", "as", "at", "here", "member", "of"}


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


def menu_choice(message, history):
    """If the bot's last message was a topic menu and the user picked an option ("1", "the second one",
    or the option's own text), return that option's search question. Otherwise None."""
    last = None
    for turn in reversed(history or []):
        if isinstance(turn, dict) and turn.get("role") == "assistant":
            last = str(turn.get("content", ""))
            break
    topic = next((t for t, reply in CLARIFY_REPLIES.items() if reply == last), None)
    if topic is None:
        return None
    options = CLARIFY_MENUS[topic][1]

    words = words_of(message)
    picked = {CHOICE_WORDS[w] for w in words if w in CHOICE_WORDS and w != "one"}
    if not picked and "one" in words:        # "one" means option 1 only on its own ("the second one" = 2)
        picked = {0}
    rest = [w for w in words if w not in CHOICE_WORDS and w not in CHOICE_FILLER]
    if len(picked) == 1 and not rest:
        return options[picked.pop()][1]
    # the user typed the option, or words from just one option ("staff", "I'm a student", "keeps disconnecting")
    detail = [w for w in words if w not in CLARIFY_FILLER and w not in CHOICE_FILLER]
    matches = [query for shown, query, _ in options if detail and set(detail) <= set(words_of(shown))]
    if len(matches) == 1:
        return matches[0]
    return None


def mentions_topic(message):
    """True if the message names one of our topics ("wifi", "printer", "brightspace", "password" ...)."""
    words = set(words_of(message))
    if re.search(r"\bwi[\s-]?fi\b", message.lower()):
        return True
    return any(words & topic_words for topic_words in TOPIC_WORDS.values())


def out_of_scope_reply():
    """Reply for questions outside our topics."""
    return ("Sorry, I can only help with these topics: " + ", ".join(config.TOPICS)
            + ". For anything else, please contact the IT Help Desk.")
