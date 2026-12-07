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

# Words of a general request for help that names no topic ("I need help", "can you help me", "I have a question")
HELP_REQUEST_WORDS = {"i", "need", "help", "can", "could", "you", "me", "have", "a", "an", "it", "question",
                      "please", "some", "with"}

# The greeting shows the start menu, so it is set below, after the menus are built.
SMALL_TALK_REPLIES = {
    "thanks": "You're welcome! Let me know if you have any other IT questions.",
    "bye": "Goodbye! Come back any time you need IT help.",
}


def small_talk_reply(message):
    """Short greetings, thanks or goodbyes ("hi", "thanks!", "bye") get a friendly fixed reply.
    A greeting or a general request for help ("hi I need help", "can you help me") gets the start menu."""
    words = words_of(message)
    if not words or len(words) > 6:
        return None
    text = " " + " ".join(words) + " "
    found = None
    # goodbye first, so "thanks, bye" gets the goodbye reply
    for kind, phrases in (("bye", GOODBYES), ("thanks", THANKS), ("greeting", GREETINGS)):
        for phrase in phrases:
            if " " + phrase + " " in text:
                text = text.replace(" " + phrase + " ", " ")
                found = found or kind
    rest = text.split()
    # anything left over must be filler, otherwise it is a real question ("thanks, how do I print?")
    if found in ("bye", "thanks"):
        if len(words) <= 4 and all(w in SMALL_TALK_FILLER for w in rest):
            return SMALL_TALK_REPLIES[found]
        return None
    if (found or {"help", "question"} & set(rest)) and all(w in SMALL_TALK_FILLER or w in HELP_REQUEST_WORDS
                                                           for w in rest):
        return SMALL_TALK_REPLIES["greeting"]
    return None


# ---------- clarify ----------

TOPIC_WORDS = {
    "printing": {"print", "printing", "printer", "printers"},
    "wifi": {"wifi", "wi-fi", "wireless"},
    "brightspace": {"brightspace", "d2l"},
    "account": {"account", "sign", "sign-in", "signin", "login", "log-in", "password", "passwords"},
    "uwinsite": {"uwinsite", "transcript", "transcripts", "grades"},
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
        ("A department Xerox printer (faculty and staff)", SUBMENU + "printing_staff", None),
    ], "Where do you want to print?"),
    "printing_staff": ("faculty and staff printing (Xerox printers with PaperCut)", [
        ("Set up a Xerox printer on your computer",
         "I am faculty or staff. How do I set up my department's Xerox printer on my computer with PaperCut, "
         "on Windows and on a Mac? Give me the steps.",
         ["printing_staff_papercut"]),
        ("Print from a personal laptop or phone",
         "I am faculty or staff. How do I print to a department Xerox printer from my personal laptop or phone "
         "with PaperCut web print, email or Mobility Print? Give me the steps.",
         ["printing_staff_papercut"]),
        ("Release a job, copy or scan at the printer",
         "I am faculty or staff. How do I release my print job at the Xerox printer with my UwinCARD, "
         "and how do I copy or scan? Give me the steps.",
         ["printing_staff_papercut"]),
    ], "What do you need help with?"),
    "printing_leddy": ("printing at Leddy Library", [
        ("From your own laptop, tablet or phone (cloud printing)",
         "How do I print at Leddy Library from my own laptop, tablet or phone with cloud printing? Give me the steps.",
         ["printing_instruction"]),
        ("From a public computer (workstation) at Leddy Library",
         "How do I print from a public workstation at Leddy Library? Give me the steps.",
         ["printing_instruction"]),
    ], "How do you want to print?"),
    # "printing error", "printer not working": first where, then that place's troubleshooting
    # (an intro ending with "." is used as the whole opening sentence, see _menu_text)
    "printing_trouble": ("Sorry you're having trouble printing.", [
        ("Leddy Library (students and the public)",
         "Printing at Leddy Library is not working: my print job did not come out, I was charged but nothing "
         "printed, or the printout has wrong characters. What should I check (paper size, money on my UWinCARD), "
         "and where do I get help?",
         ["printing_instruction"]),
        ("Law Library",
         "Printing at the Law Library is not working: I get an error or my print job did not come out. "
         "What should I check, and who do I contact?",
         ["printing_law_library"]),
        ("A department Xerox printer (faculty and staff)",
         "I am faculty or staff and printing to my department Xerox printer is not working. Give me the fix for "
         "each of these, one line each: a \"printing denied\" email, the printer is missing from my list, "
         "the printer is greyed out, my job will not release, my job is \"held for resources\" (the driver is set to A4 instead of Letter).",
         ["printing_staff_papercut"]),
    ], "Where are you printing?"),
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
        ("You can't log in to Brightspace",
         "I can't log in to Brightspace. First, how do I check that my password is correct, and how do I reset it "
         "if it is wrong? Then, what else can I try?",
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
         "How do I see my grades and my instructor's feedback in Brightspace? What if I can't sign in to see them, "
         "and where are my final grades?",
         ["brightspace_student_faq"]),
    ], "What do you need help with?"),
    "uwinsite": ("transcripts and grades in UWinsite Student", [
        ("An unofficial transcript (free, print it yourself)",
         "How do I get an unofficial transcript from UWinsite Student? Give me the steps.",
         ["uwinsite_transcripts_grades"]),
        ("An official transcript (sent to a school or employer)",
         "How do I order an official transcript in UWinsite Student, and how do I pay for it? Give me the steps.",
         ["uwinsite_transcripts_grades"]),
        ("Your final grades",
         "How do I see my final grades in UWinsite Student, and when are final grades posted? Give me the steps.",
         ["uwinsite_transcripts_grades"]),
    ], "What do you need?"),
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

# "start over" / "menu" shows every topic. Each option opens that topic's menu.
START_TOPICS = [("Printing", "printing"), ("Wi-Fi", "wifi"), ("Brightspace", "brightspace"),
                ("Account sign-in and password (including MFA)", "account"),
                ("Transcripts and grades (UWinsite Student)", "uwinsite")]
CLARIFY_MENUS["start"] = ("Sure, here are all the topics.", [(shown, SUBMENU + key, None) for shown, key in START_TOPICS],
                          "What do you need help with?")

# The menu one level up from each menu, for "back": a submenu's parent is the menu with the option
# that opens it (printing_leddy -> printing); a topic menu's parent is the start menu.
PARENT_MENU = {key: "start" for key in CLARIFY_MENUS if key != "start"}
for _parent, (_, _options, *_) in CLARIFY_MENUS.items():
    for _, _query, _ in _options:
        if _query.startswith(SUBMENU) and _parent != "start":
            PARENT_MENU[_query[len(SUBMENU):]] = _parent

# search question -> the articles it may use
OPTION_ARTICLES = {query: files for menu in CLARIFY_MENUS.values() for _, query, files in menu[1] if files}

# Fixed lines added under the answer to some menu options. The Wi-Fi settings are the same on every device,
# so the device differences (from wifi_connect) are listed here instead of asking which device first.
WIFI_DEVICE_TIPS = ("Device tips:\n"
                    "- iPhone or iPad: if asked to trust a certificate, tap Trust.\n"
                    "- Android: tap Advanced settings to see all the fields.\n"
                    "- Windows and Mac: usually only ask for your username and password.")
WIFI_DEVICE_FOLLOW_UP = "Still not connecting? Tell me your device (iPhone, Android, Windows or Mac)."
OPTION_EXTRAS = {query: (WIFI_DEVICE_TIPS, WIFI_DEVICE_FOLLOW_UP)
                 for _, query, files in CLARIFY_MENUS["wifi"][1] if files == ["wifi_connect"]}
PRINT_TROUBLE_FOLLOW_UP = ("Still not working? Tell me the exact error message, or contact the IT Service Desk "
                           "at 519-253-3000 ext. 4440.")
STAFF_PRINT_TICKET = ("Still stuck? Open a ticket: "
                      "https://uwindsor.teamdynamix.com/TDClient/1975/Portal/Requests/ServiceDet?ID=12456")
OPTION_EXTRAS.update({query: (STAFF_PRINT_TICKET if files == ["printing_staff_papercut"] else "",
                              PRINT_TROUBLE_FOLLOW_UP)
                      for _, query, files in CLARIFY_MENUS["printing_trouble"][1]})

# After the device tips, "iPhone" means "it still doesn't connect on my iPhone": answer with that device's
# forget-and-reconnect steps from wifi_connect.
RECONNECT_DEVICES = {"iphone": "iPhone", "ipad": "iPhone", "android": "Android", "windows": "Windows",
                     "pc": "Windows", "mac": "Mac", "macbook": "Mac"}
RECONNECT_QUESTIONS = {name: "My " + name + " still won't connect to the university Wi-Fi. How do I forget the Wi-Fi "
                       "network and reconnect on " + name + "? Give me the steps."
                       for name in set(RECONNECT_DEVICES.values())}
OPTION_ARTICLES.update({q: ["wifi_connect"] for q in RECONNECT_QUESTIONS.values()})


def device_after_tips(message, history):
    """ "iPhone" right after an answer with the Wi-Fi device tips -> the iPhone reconnect question. Otherwise None."""
    last = next((t.get("content", "") for t in reversed(history or [])
                 if isinstance(t, dict) and t.get("role") == "assistant"), "")
    if WIFI_DEVICE_TIPS not in str(last):
        return None
    words = [w for w in words_of(message) if w not in CLARIFY_FILLER and w not in {"using", "use", "an", "on"}]
    devices = {RECONNECT_DEVICES[w] for w in words if w in RECONNECT_DEVICES}
    if len(devices) != 1 or len(words) > 3:      # "iPhone", "my android", "on windows"; not a whole new question
        return None
    return RECONNECT_QUESTIONS[devices.pop()]


MENU_FOLLOW_UP = ("Reply with the number of your choice, type \"back\" to go back, "
                  "or describe your problem in your own words.")

def _menu_body(intro, options, question="Which of these fits best?"):
    """The question and the numbered options. This part identifies a menu (see reply_menu)."""
    return question + "\n" + "\n".join(str(i) + ". " + shown for i, (shown, _, _) in enumerate(options, start=1))


def _menu_text(intro, options, question="Which of these fits best?"):
    opening = intro if intro.endswith(".") else "Sure, I can help with " + intro + "."
    return opening + " " + _menu_body(intro, options, question)


CLARIFY_REPLIES = {topic: _menu_text(*menu) for topic, menu in CLARIFY_MENUS.items()}

# A greeting or "yes" shows the start menu under its first line; reply_menu() still finds the menu.
MENU_BODIES = {topic: _menu_body(*menu) for topic, menu in CLARIFY_MENUS.items()}
SMALL_TALK_REPLIES["greeting"] = "Hi! I'm the IT Help Desk assistant. " + MENU_BODIES["start"]
YES_REPLY = "Sure! " + MENU_BODIES["start"]

# A short "no" or "yes" on its own, after an answer (whole message only: "no internet" is a real question).
# "ni", "noo" and "nop" are typos of "no".
CLOSING_PHRASES = {"no", "nope", "nah", "no thanks", "no thank you", "nothing", "nothing else", "that's all",
                   "thats all", "i'm good", "im good", "all good", "ni", "noo", "nop"}
YES_PHRASES = {"yes", "yeah", "yep", "sure", "ok", "okay"}
CLOSING_REPLY = ("Okay! If your problem still isn't solved, tell me what happens (for example the error message), "
                 "or contact the IT Service Desk at 519-253-3000 ext. 4440. Otherwise, glad I could help!")


def short_reply(message):
    """ "no" / "that's all" -> the closing reply; "yes" / "ok" -> the start menu. None for anything longer."""
    text = " ".join(words_of(message))
    if text in CLOSING_PHRASES:
        return CLOSING_REPLY
    if text in YES_PHRASES:
        return YES_REPLY
    return None


def reply_menu(content):
    """The menu a bot message shows, or None. It is found by its question and options at the end of the
    message, so the greeting ("Hi! I'm ... What do you need help with? 1. Printing ...") counts as the start menu."""
    content = str(content)
    found = [t for t, body in MENU_BODIES.items() if content.endswith(body)]
    return max(found, key=lambda t: len(MENU_BODIES[t])) if found else None

# Ways to answer a menu by position: "2", "2.", "option 2", "the second one", "number two"
CHOICE_WORDS = {"1": 0, "one": 0, "first": 0, "2": 1, "two": 1, "second": 1, "3": 2, "three": 2, "third": 2,
                "4": 3, "four": 3, "fourth": 3, "5": 4, "five": 4, "fifth": 4}
CHOICE_FILLER = {"option", "number", "no", "the", "please", "i", "pick", "choose", "it's", "its", "is",
                 "live", "living", "work", "working", "as", "at", "here", "member", "of",
                 # corrections: "oops sorry, student", "actually I'm staff", "I meant the guest one"
                 "oops", "sorry", "actually", "wait", "oh", "ok", "okay", "mean", "meant", "i'm", "im", "am",
                 "a", "an", "my", "bad", "nope", "instead", "rather"}


def _same_word(w):
    """ "students" and "student" count as the same word when matching a reply to a menu option."""
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w


# General words of a question that still names no detail ("how do I connect to the university wifi").
# Only used here: a group (student, staff, guest), a network (eduroam) or a device still counts as a detail.
CLARIFY_GENERIC = {"how", "do", "does", "to", "connect", "connecting", "join", "use", "get", "university",
                   "campus", "uwindsor", "school", "on", "the", "can", "what", "where", "set", "up", "setup"}

# Words that say something is wrong but not what ("printing error", "printer not working", "can't print").
# With only a topic and these words, the user is asked where/what first (printing -> printing_trouble).
PROBLEM_WORDS = {"error", "errors", "problem", "problems", "issue", "issues", "trouble", "not", "working",
                 "work", "works", "broken", "fail", "fails", "failed", "failing", "failure", "can't", "cant",
                 "cannot", "won't", "wont", "doesn't", "doesnt", "isn't", "isnt", "stopped", "job", "jobs"}
TROUBLE_MENUS = {"printing": "printing_trouble", "wifi": "wifi"}   # Wi-Fi: its normal menu asks who you are


def clarify_reply(message):
    """A message that names only a topic ("I need help with printing", "how do I print") gets one question
    with options.
    Printing or Wi-Fi with only vague problem words ("printing error", "wifi not working") gets that topic's
    troubleshooting menu (TROUBLE_MENUS). For other topics those words still count as details
    ("I can't sign in" goes to the search)."""
    all_words = words_of(message)
    problem = any(w in PROBLEM_WORDS for w in all_words)
    # "student" is skipped only for the topic button "Transcripts and grades (UWinsite Student)"
    words = [w for w in all_words if w not in CLARIFY_FILLER and w not in CLARIFY_GENERIC
             and not (w == "student" and "uwinsite" in all_words)]
    vague = [w for w in words if w in PROBLEM_WORDS]
    words = [w for w in words if w not in PROBLEM_WORDS]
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
    if len(topics) != 1:           # two topics at once ("printing and wifi"): let the model handle it
        return None
    topic = topics.pop()
    if vague and topic not in TROUBLE_MENUS:
        return None
    return CLARIFY_REPLIES[TROUBLE_MENUS[topic] if problem and topic in TROUBLE_MENUS else topic]


def menus_shown(history):
    """The menus the bot showed in this chat, oldest first, e.g. ["printing", "printing_staff"]."""
    shown = []
    for turn in history or []:
        if isinstance(turn, dict) and turn.get("role") == "assistant":
            topic = reply_menu(turn.get("content", ""))
            if topic:
                shown.append(topic)
    return shown


def last_reply_menu(history):
    """The menu the bot's last message showed, or None if its last message was not a menu."""
    for turn in reversed(history or []):
        if isinstance(turn, dict) and turn.get("role") == "assistant":
            return reply_menu(turn.get("content", ""))
    return None


def _option_by_words(message, options):
    """The one option whose text contains every detail word of the message ("staff", "I'm a student"), or None."""
    words = words_of(message)
    detail = {_same_word(w) for w in words if w not in CLARIFY_FILLER and w not in CHOICE_FILLER}
    if not detail:
        return None
    matches = [query for shown, query, _ in options if detail <= {_same_word(w) for w in words_of(shown)}]
    return matches[0] if len(matches) == 1 else None


def menu_choice(message, history):
    """If the user picked an option of a menu the bot showed, return that option's search question.
    The latest menu takes a number ("1", "the second one") or the option's words; an earlier menu takes
    only words, so the user can correct a choice ("oops sorry, student" after picking the staff option)."""
    latest = last_reply_menu(history)
    if latest:
        options = CLARIFY_MENUS[latest][1]
        words = words_of(message)
        picked = {CHOICE_WORDS[w] for w in words if w in CHOICE_WORDS and w != "one"}
        if not picked and "one" in words:        # "one" means option 1 only on its own ("the second one" = 2)
            picked = {0}
        rest = [w for w in words if w not in CHOICE_WORDS and w not in CHOICE_FILLER]
        if len(picked) == 1 and not rest:
            n = picked.pop()
            return options[n][1] if n < len(options) else None     # "3" on a two-option menu
        query = _option_by_words(message, options)
        if query:
            return query
    if len(words_of(message)) > 6:               # a whole new question, not a correction
        return None
    for topic in reversed(menus_shown(history)):  # earlier menus, newest first
        if topic != latest:
            query = _option_by_words(message, CLARIFY_MENUS[topic][1])
            if query:
                return query
    return None


BACK_PHRASES = {"back", "go back", "previous", "previous menu", "back to menu", "back to previous menu", "undo"}
START_PHRASES = {"start over", "restart", "start again", "main menu", "menu", "home", "beginning", "start",
                 "show menu", "topics", "show topics", "back to start", "back to main menu", "back to beginning"}


def navigation_reply(message, history):
    """ "back" -> the menu one level up (after an answer: the menu that led to it).
    "start over" / "menu" -> the start menu with every topic. Otherwise None."""
    raw = " ".join(words_of(message))
    short = " ".join(w for w in words_of(message) if w not in {"please", "can", "we", "i", "want", "take", "me",
                                                             "the", "let's", "lets", "go", "just", "a"})
    if {raw, short} & START_PHRASES:
        return CLARIFY_REPLIES["start"]
    if not {raw, short} & BACK_PHRASES:
        return None
    latest = last_reply_menu(history)
    if latest:                                   # on a menu: go one level up
        return CLARIFY_REPLIES[PARENT_MENU.get(latest, "start")]
    shown = menus_shown(history)                 # after an answer: the menu that led to it
    return CLARIFY_REPLIES[shown[-1]] if shown else CLARIFY_REPLIES["start"]


# More words that only come up in questions about our topics. A message with one of these (or a topic word)
# is always in scope; a message without them needs a high search score (config.MIN_SCORE).
# Common typos are included, because a typo also lowers the search score.
SCOPE_WORDS = {
    "printing": {"printout", "printouts", "prints", "printed", "copies", "photocopy", "printng", "priting",
                 "printr", "printor", "a4", "toner", "scan", "scanner", "scanning", "copier", "photocopier", "xerox",
                 "papercut", "mfd", "fax",
                 "uwincard"},
    "wifi": {"eduroam", "uwinreslife", "uwinsecure", "internet", "online", "network", "connect", "connecting",
             "connection", "disconnect", "disconnecting", "disconnects", "wfi", "wify", "wiif", "wiifi"},
    "brightspace": {"brightspce", "brighspace", "brightpsace", "pulse", "quiz", "quizzes", "turnitin",
                    "assignment", "assignments"},
    "uwinsite": {"uwinsitestudent", "gpa", "unofficial", "official", "grade", "standing", "appeal"},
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


# Words that show a printing question is about faculty/staff printing (department Xerox printers, PaperCut).
STAFF_PRINT_WORDS = {"staff", "faculty", "employee", "professor", "instructor", "department", "departmental",
                     "office", "xerox", "papercut", "mfd", "mobility", "print-deploy", "fax"}


def excluded_articles(message):
    """Articles a free-text question must not use. Printing questions mean Leddy Library (the main library,
    open to students and the public) unless they say otherwise, so the Law Library article is left out unless
    "law" is mentioned, and the staff Xerox/PaperCut article unless a staff word is; otherwise their different
    prices and steps get mixed into Leddy answers."""
    words = set(words_of(message))
    excluded = []
    if "law" not in words:
        excluded.append("printing_law_library")
    if not words & STAFF_PRINT_WORDS:
        excluded.append("printing_staff_papercut")
    return excluded or None


# Device names. A message that is only a device ("iPhone", "my laptop") names no problem yet,
# so the bot asks what they need help with instead of calling it off-topic.
DEVICE_NAMES = {"iphone": "iPhone", "ipad": "iPad", "android": "Android phone", "phone": "phone",
                "mac": "Mac", "macbook": "MacBook", "windows": "Windows computer", "laptop": "laptop",
                "chromebook": "Chromebook", "computer": "computer", "pc": "PC", "tablet": "tablet"}


def device_only_reply(message):
    """ "iPhone" -> asks what they need help with on their iPhone. None if the message says more than a device."""
    words = [w for w in words_of(message) if w not in CLARIFY_FILLER and w not in {"using", "use", "an", "on"}]
    if len(words) != 1 or words[0] not in DEVICE_NAMES:
        return None
    return ("Sure, what do you need help with on your " + DEVICE_NAMES[words[0]] + "? "
            "I can help with: " + ", ".join(config.TOPICS) + ".")


def out_of_scope_reply():
    """Reply for questions outside our topics."""
    return ("Sorry, I can only help with these topics: " + ", ".join(config.TOPICS)
            + ". For anything else, please contact the IT Help Desk.")
