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

# An option whose question starts with SUBMENU opens another menu instead of searching.
SUBMENU = "MENU:"

# Each topic's menu: (intro, [(option shown to the user, question used for the search, articles to use)],
# optional question to ask instead of "Which of these fits best?").
# The search question names the topic, so "1" after the Wi-Fi menu finds the Wi-Fi articles,
# and the article list stops a close-but-wrong article (like guest Wi-Fi) from mixing into the answer.
CLARIFY_MENUS = {
    # printing: first where (Leddy or Law Library), then for Leddy how (own device or public workstation)
    "printing": ("printing", [
        ("Leddy Library (students and the public)", SUBMENU + "printing_leddy", None),
        ("Law Library",
         "How do I print at the Law Library? Who can print there, how do I print from a workstation "
         "or from my own device, and how much does it cost?",
         ["printing_law_library"]),
    ], "Where do you want to print?"),
    "printing_leddy": ("printing at Leddy Library", [
        ("From your own laptop, tablet or phone (cloud printing)",
         "How do I print at Leddy Library from my own laptop, tablet or phone with cloud printing? Give me the steps.",
         ["printing_instruction"]),
        ("From a public computer (workstation) at Leddy Library",
         "How do I print from a public workstation at Leddy Library? Give me the steps.",
         ["printing_instruction"]),
    ], "How do you want to print?"),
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
        ("Assignments, quizzes or grades", SUBMENU + "brightspace_coursework", None),
    ]),
    "brightspace_coursework": ("your Brightspace coursework", [
        ("Submitting an assignment (or Turnitin)",
         "Where is the guide for submitting an assignment in Brightspace, how do I know my submission went through, "
         "and how does Turnitin work?",
         ["brightspace_student_faq"]),
        ("Taking a quiz or test",
         "How do I take a quiz in Brightspace, and how do I get another attempt?",
         ["brightspace_student_faq"]),
        ("Seeing your grades or feedback",
         "How do I see my grades and my instructor's feedback in Brightspace?",
         ["brightspace_student_faq"]),
    ], "What do you need help with?"),
    "account": ("your account", [
        ("You forgot your password", "I forgot my UWin account password", ["account_password_forgot"]),
        ("Your account is locked", "My UWin account is locked", ["account_password_forgot"]),
        ("MFA (setup, a new phone, or sign-in methods)", SUBMENU + "account_mfa", None),
    ]),
    "account_mfa": ("multi-factor authentication (MFA)", [
        ("Setting it up for the first time (\"More information required\")",
         "How do I set up MFA for the first time with Microsoft Authenticator? Give me the steps.",
         ["account_mfa_setup", "account_mfa_authenticator"]),
        ("You got a new phone or lost your phone",
         "I got a new phone or lost my phone. How do I move Microsoft Authenticator to the new phone, "
         "or get my MFA reset?",
         ["account_mfa_new_phone"]),
        ("Add, change or remove a sign-in method",
         "How do I add, change or remove an MFA sign-in method?",
         ["account_mfa_new_phone"]),
    ], "What do you need help with?"),
}

# search question -> the articles it may use
OPTION_ARTICLES = {query: files for menu in CLARIFY_MENUS.values() for _, query, files in menu[1] if files}

MENU_FOLLOW_UP = "Reply with the number of your choice, or describe your problem in your own words."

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
        n = picked.pop()
        return options[n][1] if n < len(options) else None     # "3" on a two-option menu

    # the user typed the option, or words from just one option ("staff", "I'm a student", "keeps disconnecting")
    detail = [w for w in words if w not in CLARIFY_FILLER and w not in CHOICE_FILLER]
    matches = [query for shown, query, _ in options if detail and set(detail) <= set(words_of(shown))]
    if len(matches) == 1:
        return matches[0]
    return None


# More words that only come up in questions about our topics. A message with one of these (or a topic word)
# is always in scope; a message without them needs a high search score (config.MIN_SCORE).
# Common typos are included, because a typo also lowers the search score.
SCOPE_WORDS = {
    "printing": {"printout", "printouts", "prints", "printed", "copies", "photocopy", "printng", "priting",
                 "printr", "printor", "a4", "toner", "scan", "scanner", "scanning", "copier", "photocopier",
                 "uwincard"},
    "wifi": {"eduroam", "uwinreslife", "uwinsecure", "internet", "online", "network", "connect", "connecting",
             "connection", "disconnect", "disconnecting", "disconnects", "wfi", "wify", "wiif", "wiifi"},
    "brightspace": {"brightspce", "brighspace", "brightpsace", "pulse", "quiz", "quizzes", "turnitin",
                    "assignment", "assignments"},
    "account": {"uwinid", "uwin", "mfa", "authenticator", "2fa", "two-factor", "factor", "passkey", "passkeys", "email", "passcode",
                "pasword", "passwrod", "passowrd", "log", "logging", "logged", "signing", "signed", "aadsts90014", "locked", "unlock", "office", "outlook"},
}


def topics_in(message):
    """The topics a message names, e.g. {"wifi"} for "my eduroam keeps dropping"."""
    words = set(words_of(message))
    found = {t for t in TOPIC_WORDS if words & (TOPIC_WORDS[t] | SCOPE_WORDS[t])}
    if re.search(r"\bwi[\s-]?fi\b", message.lower()):
        found.add("wifi")
    return found


def mentions_topic(message):
    """True if the message names one of our topics ("wifi", "printout", "eduroam", "mfa" ...)."""
    return bool(topics_in(message))


# Words that show a short message continues the previous question ("that didn't work", "what about android").
FOLLOW_UP_WORDS = {
    "didn't", "didnt", "doesn't", "doesnt", "don't", "dont", "won't", "wont", "can't", "cant", "not", "no",
    "still", "same", "again", "error", "errors", "fail", "fails", "failed", "failing", "work", "works",
    "working", "worked", "help", "helped", "next", "nothing", "wrong", "happens", "happened", "about",
    "that", "this", "there", "then", "cost", "android", "iphone", "ipad", "mac", "windows", "phone", "laptop",
}


def is_follow_up(message):
    """True if a short message sounds like it continues the previous question, so it is searched together
    with it. "i am hungry" or "who won the game" are not: they stay off-topic on their own."""
    return bool(set(words_of(message)) & FOLLOW_UP_WORDS)


def excluded_articles(message):
    """Articles a free-text question must not use. Printing questions mean Leddy Library (the main library,
    open to the public) unless they mention the Law Library, so the Law Library article is left out;
    otherwise its different prices and steps get mixed into Leddy answers."""
    if "law" in words_of(message):
        return None
    return ["printing_law_library"]


def out_of_scope_reply():
    """Reply for questions outside our topics."""
    return ("Sorry, I can only help with these topics: " + ", ".join(config.TOPICS)
            + ". For anything else, please contact the IT Help Desk.")
