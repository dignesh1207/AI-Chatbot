# Checks the fixed replies in app/router.py and app/guard.py. No model or Ollama needed.
# Run from the project folder:   python tests/test_router.py
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import guard, pipeline, router


def reply_name(text):
    """Which fixed reply a router function gave, e.g. 'thanks' or 'printing' (None if it gave none)."""
    if text is None:
        return None
    if text == router.HISTORY_REPLY:
        return "history"
    for name, reply in list(router.SMALL_TALK_REPLIES.items()) + list(router.CLARIFY_REPLIES.items()):
        if text == reply:
            return name
    return "unknown reply"


def small_talk(message):
    return reply_name(router.small_talk_reply(message))


def history(message):
    return reply_name(router.history_reply(message))


def clarify(message):
    return reply_name(router.clarify_reply(message))


WIFI_MENU = [{"role": "user", "content": "wi-fi"}, {"role": "assistant", "content": router.CLARIFY_REPLIES["wifi"]}]
PRINT_MENU = [{"role": "assistant", "content": router.CLARIFY_REPLIES["printing"]}]
LEDDY_MENU = [{"role": "assistant", "content": router.CLARIFY_REPLIES["printing_leddy"]}]


def choice_after_wifi_menu(message):
    """Which Wi-Fi option (1-3) the message picks after the Wi-Fi menu, or None."""
    return option_number(router.menu_choice(message, WIFI_MENU), "wifi")


def choice_after_print_menu(message):
    return option_number(router.menu_choice(message, PRINT_MENU), "printing")


def choice_after_leddy_menu(message):
    return option_number(router.menu_choice(message, LEDDY_MENU), "printing_leddy")


MFA_MENU = [{"role": "assistant", "content": router.CLARIFY_REPLIES["account_mfa"]}]
COURSEWORK_MENU = [{"role": "assistant", "content": router.CLARIFY_REPLIES["brightspace_coursework"]}]
ACCOUNT_MENU = [{"role": "assistant", "content": router.CLARIFY_REPLIES["account"]}]


def choice_after_mfa_menu(message):
    return option_number(router.menu_choice(message, MFA_MENU), "account_mfa")


def choice_after_coursework_menu(message):
    return option_number(router.menu_choice(message, COURSEWORK_MENU), "brightspace_coursework")


def account_option_3_opens_mfa_menu(message):
    return router.menu_choice(message, ACCOUNT_MENU) == router.SUBMENU + "account_mfa"


WIFI_STUDENT_CHAT = WIFI_MENU + [{"role": "user", "content": "1"},
                                 {"role": "assistant", "content": "As a student, use eduroam ..."}]
WIFI_IPHONE_CHAT = WIFI_STUDENT_CHAT + [{"role": "user", "content": "does it work for iphone?"},
                                       {"role": "assistant", "content": "Yes ..."}]


LONG_WIFI_CHAT = WIFI_IPHONE_CHAT + [{"role": "user", "content": "iphone"}, {"role": "assistant", "content": "Yes ..."},
                                    {"role": "user", "content": "ok"}, {"role": "assistant", "content": "Anything else?"}]


def long_chat_keeps_wifi(message):
    """The Wi-Fi menu is more than MAX_HISTORY messages back, and the follow-up still finds it."""
    return router.topics_in(pipeline.search_text(message, LONG_WIFI_CHAT)) == {"wifi"}


def follow_up_keeps_wifi(message):
    """After "wifi" -> "1" (student), is a follow-up still searched as a Wi-Fi question?"""
    return router.topics_in(pipeline.search_text(message, WIFI_STUDENT_CHAT)) == {"wifi"}


def second_follow_up_keeps_wifi(message):
    """Same, after an earlier follow-up that named no topic itself."""
    return router.topics_in(pipeline.search_text(message, WIFI_IPHONE_CHAT)) == {"wifi"}


def device_only(message):
    return router.device_only_reply(message) is not None


def gets_device_tips(message):
    """Does the Wi-Fi option this message picks get the device tips under its answer?"""
    return router.menu_choice(message, WIFI_MENU) in router.OPTION_EXTRAS


AFTER_TIPS = WIFI_MENU + [{"role": "user", "content": "1"},
                          {"role": "assistant", "content": "1. Select eduroam ...\n\n" + router.WIFI_DEVICE_TIPS}]


def reconnect_device(message):
    """Which device's reconnect steps a message asks for, right after the Wi-Fi device tips (None if none)."""
    q = router.device_after_tips(message, AFTER_TIPS)
    return next((name for name, query in router.RECONNECT_QUESTIONS.items() if query == q), None)


def A(topic):
    return {"role": "assistant", "content": router.CLARIFY_REPLIES[topic]}


def U(text):
    return {"role": "user", "content": text}


# the user's real chat: printing -> 3 (staff) -> 1 (an answer) -> "oops sorry student"
STAFF_ANSWERED = [U("printing"), A("printing"), U("3"), A("printing_staff"), U("1"),
                  {"role": "assistant", "content": "To set up your department's Xerox printer ..."}]
STAFF_MENU_OPEN = [U("printing"), A("printing"), U("3"), A("printing_staff")]
WIFI_ANSWERED = [U("wifi"), A("wifi"), U("2"), {"role": "assistant", "content": "To connect to uwinsecure ..."}]
MFA_MENU_OPEN = [U("account"), A("account"), U("3"), A("account_mfa")]


TROUBLE_MENU = [U("printing error"), A("printing_trouble")]


def trouble_option_articles(message):
    """Which article the printing-trouble option picked by this message may use (None if no option)."""
    query = router.menu_choice(message, TROUBLE_MENU)
    return router.OPTION_ARTICLES.get(query, [None])[0] if query else None


def trouble_option_extras(message):
    """What the trouble answer gets added: the error-message follow-up, plus the ticket link for staff."""
    extra = router.OPTION_EXTRAS.get(router.menu_choice(message, TROUBLE_MENU))
    if not extra or extra[1] != router.PRINT_TROUBLE_FOLLOW_UP:
        return None
    return "ticket link" if extra[0] == router.STAFF_PRINT_TICKET else "follow-up only"


def back_from_trouble_menu(message):
    return menu_key(router.navigation_reply(message, TROUBLE_MENU))


def opening_lines(message):
    """The first line of the fixed reply for "hi" / "yes" / "start over", to check it reads well."""
    text = router.small_talk_reply(message) or router.short_reply(message) or router.navigation_reply(message, [])
    return text.splitlines()[0] if text else None


def menu_key(text):
    return next((k for k, v in router.CLARIFY_REPLIES.items() if v == text), None)


def correct_after_staff_answer(message):
    return router.menu_choice(message, STAFF_ANSWERED)


def correct_on_staff_menu(message):
    return router.menu_choice(message, STAFF_MENU_OPEN)


def correct_after_wifi_answer(message):
    q = router.menu_choice(message, WIFI_ANSWERED)
    return option_number(q, "wifi") if q else None


def nav_on_staff_menu(message):
    return menu_key(router.navigation_reply(message, STAFF_MENU_OPEN))


def nav_after_staff_answer(message):
    return menu_key(router.navigation_reply(message, STAFF_ANSWERED))


def nav_on_mfa_menu(message):
    return menu_key(router.navigation_reply(message, MFA_MENU_OPEN))


def nav_on_start_menu(message):
    return menu_key(router.navigation_reply(message, [A("start")]))


def nav_new_chat(message):
    return menu_key(router.navigation_reply(message, []))


def pick_on_start_menu(message):
    return router.menu_choice(message, [A("start")])


def choice_without_menu(message):
    return option_number(router.menu_choice(message, [{"role": "assistant", "content": "Goodbye!"}]), "wifi")


def option_number(query, topic):
    for i, (_, q, _) in enumerate(router.CLARIFY_MENUS[topic][1], start=1):
        if q == query:
            return i
    return None if query is None else "unknown"


def topic(message):
    return router.mentions_topic(message)


def staff_article_allowed(message):
    return "printing_staff_papercut" not in (router.excluded_articles(message) or [])


STAFF_PRINT_MENU = [{"role": "assistant", "content": router.CLARIFY_REPLIES["printing_staff"]}]


def choice_after_staff_print_menu(message):
    return option_number(router.menu_choice(message, STAFF_PRINT_MENU), "printing_staff")


def law_article_allowed(message):
    return "printing_law_library" not in (router.excluded_articles(message) or [])


def follow_up(message):
    return router.is_follow_up(message)


def guard_kind(message):
    """The kind of safety reply ('security', 'password', 'abuse'), or None if the message is allowed."""
    hit = guard.check(message)
    return hit["kind"] if hit else None


def short(message):
    """'closing' for a short "no", 'yes' for a short "yes", None for anything else."""
    text = router.short_reply(message)
    return {router.CLOSING_REPLY: "closing", router.YES_REPLY: "yes"}.get(text)


def bot(message, chat=None):
    """The whole bot (pipeline.answer) for a message the router answers, so no model is needed:
    the menu the reply shows and whether its pills show, or 'closing' for the closing reply."""
    reply = pipeline.answer(message, chat or [])
    if reply["answer"] == router.CLOSING_REPLY:
        return "closing"
    return router.reply_menu(reply["answer"]), reply["follow_up"] == router.MENU_FOLLOW_UP


GREETED = [U("hi"), {"role": "assistant", "content": router.SMALL_TALK_REPLIES["greeting"]}]
SAID_YES = WIFI_ANSWERED + [U("yes"), {"role": "assistant", "content": router.YES_REPLY}]


def after_greeting(message):
    return bot(message, GREETED)


def after_yes(message):
    return bot(message, SAID_YES)


def after_answer(message):
    return bot(message, WIFI_ANSWERED)


def greeting_capitals(message):
    """The greeting lists the topics with their proper capitals (no lowercased topic names)."""
    text = router.small_talk_reply(message) or ""
    return all(name in text for name in ("Printing", "Wi-Fi", "Brightspace", "UWinsite Student"))

# (message, function, expected result)
CASES = [
    # small talk: greetings, thanks, goodbyes
    ("hi", small_talk, "greeting"),
    ("Hello!", small_talk, "greeting"),
    ("Good morning", small_talk, "greeting"),
    ("hey there", small_talk, "greeting"),
    ("thanks!", small_talk, "thanks"),
    ("Thank you so much", small_talk, "thanks"),
    ("thx", small_talk, "thanks"),
    ("ty", small_talk, "thanks"),
    ("Bye", small_talk, "bye"),
    ("see you later", small_talk, "bye"),
    ("thanks, bye!", small_talk, "bye"),
    # small talk mixed with a question, or too long, goes on to the model
    ("thanks, how do I print?", small_talk, None),
    ("hi, my wifi keeps dropping", small_talk, None),
    ("hello can you please help me now", small_talk, None),
    ("this is it", small_talk, None),          # "hi" and "ty" inside other words do not count
    ("", small_talk, None),

    # history
    ("delete my chat", history, "history"),
    ("Can you clear our conversation?", history, "history"),
    ("please forget my chat history", history, "history"),
    ("erase this conversation", history, "history"),
    ("how do I clear the print queue", history, None),
    ("how do I clear my browser history", history, None),
    ("I forgot my password", history, None),
    ("", history, None),

    # clarify: the topic buttons and short topic-only messages
    ("I need help with printing", clarify, "printing"),
    ("I need help with wi-fi", clarify, "wifi"),
    ("I need help with brightspace", clarify, "brightspace"),
    ("I need help with account sign-in and password", clarify, "account"),
    ("printing", clarify, "printing"),
    ("wifi help", clarify, "wifi"),
    ("d2l problem", clarify, "brightspace"),
    ("hi, I need help with my password", clarify, "account"),
    ("Transcripts and grades (UWinsite Student)", clarify, "uwinsite"),
    ("transcript", clarify, "uwinsite"),
    ("uwinsite", clarify, "uwinsite"),
    ("Hey, i am having issue with wifi", clarify, "wifi"),
    ("I'm getting a problem with the printer", clarify, "printing_trouble"),
    # vague printing / Wi-Fi problems: ask where (printing) or who (Wi-Fi) first
    ("printing error", clarify, "printing_trouble"),
    ("Printing error!", clarify, "printing_trouble"),
    ("printer not working", clarify, "printing_trouble"),
    ("my printer is not working", clarify, "printing_trouble"),
    ("can't print", clarify, "printing_trouble"),
    ("i cant print", clarify, "printing_trouble"),
    ("printer is broken", clarify, "printing_trouble"),
    ("my print job failed", clarify, "printing_trouble"),
    ("printing issue", clarify, "printing_trouble"),
    ("wifi not working", clarify, "wifi"),
    ("wifi error", clarify, "wifi"),
    ("my wifi doesn't work", clarify, "wifi"),
    # real details still go to the search, and other topics are unchanged
    ("printing denied email", clarify, None),
    ("my print job is held for resources", clarify, None),
    ("printer missing from my list", clarify, None),
    ("brightspace not working", clarify, None),
    ("password not working", clarify, None),
    # details present, or more than one topic, goes on to the model
    ("my print job is stuck in the queue", clarify, None),
    ("how do I print from my laptop", clarify, None),
    ("wifi keeps disconnecting on my phone", clarify, None),
    ("I can't sign in", clarify, None),
    ("printing and wifi", clarify, None),
    ("my course is not showing up in brightspace", clarify, None),
    ("", clarify, None),

    # menu answers: a number or the option text after a topic menu
    ("1", choice_after_wifi_menu, 1),
    ("2.", choice_after_wifi_menu, 2),
    ("option 3", choice_after_wifi_menu, 3),
    ("the second one", choice_after_wifi_menu, 2),
    ("Student (eduroam, or uwinreslife in residence)", choice_after_wifi_menu, 1),   # clicked/typed in full
    ("student", choice_after_wifi_menu, 1),
    ("I'm a student", choice_after_wifi_menu, 1),
    ("I live in residence", choice_after_wifi_menu, 1),
    ("I work here as staff", choice_after_wifi_menu, 2),
    ("my laptop", choice_after_wifi_menu, None),
    ("staff", choice_after_wifi_menu, 2),
    ("faculty", choice_after_wifi_menu, 2),
    ("I am a guest", choice_after_wifi_menu, 3),
    ("visitor", choice_after_wifi_menu, 3),
    ("1", choice_after_print_menu, 1),               # Leddy: opens the Leddy menu
    ("leddy", choice_after_print_menu, 1),
    ("2", choice_after_print_menu, 2),
    ("law library", choice_after_print_menu, 2),
    ("3", choice_after_print_menu, 3),           # opens the faculty and staff printing menu
    ("1", choice_after_leddy_menu, 1),
    ("cloud printing", choice_after_leddy_menu, 1),
    ("my laptop", choice_after_leddy_menu, 1),
    ("2", choice_after_leddy_menu, 2),
    ("public computer", choice_after_leddy_menu, 2),
    ("workstation", choice_after_leddy_menu, 2),
    # account menu option 3 opens the MFA menu
    ("3", account_option_3_opens_mfa_menu, True),
    ("mfa", account_option_3_opens_mfa_menu, True),
    ("1", choice_after_mfa_menu, 1),
    ("first time", choice_after_mfa_menu, 1),
    ("new phone", choice_after_mfa_menu, 2),
    ("i lost my phone", choice_after_mfa_menu, 2),
    ("3", choice_after_mfa_menu, 3),
    ("remove a method", choice_after_mfa_menu, 3),
    # Brightspace coursework menu
    ("1", choice_after_coursework_menu, 1),
    ("turnitin", choice_after_coursework_menu, 1),
    ("quiz", choice_after_coursework_menu, 2),
    ("grades", choice_after_coursework_menu, 3),
    ("1", choice_without_menu, None),               # no menu before it: nothing to pick from
    ("1 and 2", choice_after_wifi_menu, None),
    ("4", choice_after_wifi_menu, None),
    ("my laptop is new", choice_after_wifi_menu, None),

    # naming a topic keeps a message in scope even with a low search score
    ("Hey, i am having issue with wifi", topic, True),
    ("my wi fi is slow", topic, True),
    ("the printer jammed", topic, True),
    ("Hi i am hungry", topic, False),
    ("my printout has weird symbols instead of letters", topic, True),
    ("first time logging in it says more information required", topic, True),
    ("eduroam askin for eap method what do i pick", topic, True),
    ("i dont want to use my phone for mfa", topic, True),
    ("my laptop won't connect", topic, True),
    ("my wfi is not working", topic, True),          # typos count too
    ("forgot my pasword", topic, True),
    ("how do i get a parking permit", topic, False),
    ("how do i book a study room", topic, False),
    ("whats the best laptop to buy for engineering", topic, False),
    ("when is the last day to drop a class", topic, False),
    ("who won the hockey game", topic, False),
    ("my turnitin report is not showing", topic, True),
    ("where is the scanner in the library", topic, True),
    ("how do i add a passkey", topic, True),
    ("i get sorry but we're having trouble signing you in", topic, True),

    # printing questions use the Law Library article only when they mention law
    ("how much is colour printing", law_article_allowed, False),
    ("can i print on a4 paper at the library", law_article_allowed, False),
    ("how much is colour printing at the law library", law_article_allowed, True),
    ("Law Library printing", law_article_allowed, True),
    ("how much is colour printing", staff_article_allowed, False),
    ("how do i release my job on the xerox", staff_article_allowed, True),
    ("i am staff how do i add my department printer", staff_article_allowed, True),
    ("papercut says printing denied", staff_article_allowed, True),
    ("papercut says printing denied", topic, True),
    ("1", choice_after_staff_print_menu, 1),
    ("my phone", choice_after_staff_print_menu, 2),
    ("scan", choice_after_staff_print_menu, 3),

    # short follow-ups are searched with the previous question; off-topic chit-chat is not
    ("that didn't work", follow_up, True),
    ("it still doesn't work", follow_up, True),
    ("what about android", follow_up, True),
    ("where is that", follow_up, True),
    ("ok what next", follow_up, True),
    ("does it work for iphone?", follow_up_keeps_wifi, True),
    ("iphone", follow_up_keeps_wifi, True),
    ("iphone", second_follow_up_keeps_wifi, True),
    ("what about android", second_follow_up_keeps_wifi, True),
    ("what about android", long_chat_keeps_wifi, True),
    ("i am hungry", follow_up_keeps_wifi, False),
    ("i am hungry", follow_up, False),
    # Wi-Fi student and staff answers end with device tips; the guest answer does not
    ("1", gets_device_tips, True),
    ("2", gets_device_tips, True),
    ("3", gets_device_tips, False),
    ("iPhone", reconnect_device, "iPhone"),
    ("my android", reconnect_device, "Android"),
    ("on windows", reconnect_device, "Windows"),
    ("mac", reconnect_device, "Mac"),
    ("how much does colour printing cost on a mac", reconnect_device, None),
    # backtracking: correct a choice in your own words, from any earlier menu
    ("oops sorry student", correct_after_staff_answer, router.SUBMENU + "printing_leddy"),
    ("actually i'm a student", correct_after_staff_answer, router.SUBMENU + "printing_leddy"),
    ("I meant the law library", correct_after_staff_answer, router.CLARIFY_MENUS["printing"][1][1][1]),
    ("oops student", correct_on_staff_menu, router.SUBMENU + "printing_leddy"),
    ("sorry i'm a student", correct_after_wifi_answer, 1),
    ("oh wait guest", correct_after_wifi_answer, 3),
    ("how do i print my thesis double sided at the library please", correct_after_staff_answer, None),
    ("i am hungry", correct_after_staff_answer, None),
    # "back" goes one level up; after an answer it shows the menu that led to it
    ("back", nav_on_staff_menu, "printing"),
    ("go back", nav_on_staff_menu, "printing"),
    ("back", nav_after_staff_answer, "printing_staff"),
    ("back", nav_on_mfa_menu, "account"),
    ("back", nav_on_start_menu, "start"),
    ("back", nav_new_chat, "start"),
    ("start over", nav_on_staff_menu, "start"),
    ("main menu", nav_after_staff_answer, "start"),
    ("menu", nav_new_chat, "start"),
    ("go to the library", nav_on_staff_menu, None),
    ("my printer is back online", nav_on_staff_menu, None),
    # the start menu lists all five topics
    ("5", pick_on_start_menu, router.SUBMENU + "uwinsite"),
    ("4", pick_on_start_menu, router.SUBMENU + "account"),
    # a device on its own gets a question back, not "outside my topics"
    ("iPhone", device_only, True),
    ("my laptop", device_only, True),
    ("i am using an android", device_only, True),
    ("my iphone is broken and wont turn on", device_only, False),
    ("hungry", device_only, False),
    ("how do i get my unofficial transcript", topic, True),
    ("what is my gpa", topic, True),
    ("who won the game", follow_up, False),
    ("what time is it", follow_up, False),
    ("tell me a joke", follow_up, False),

    # greetings and general requests for help open the start menu (with pills); "1" then opens printing
    ("hi", small_talk, "greeting"),
    ("hello", small_talk, "greeting"),
    ("hi there", small_talk, "greeting"),
    ("good morning", small_talk, "greeting"),
    ("Hi I need help", small_talk, "greeting"),
    ("I need help", small_talk, "greeting"),
    ("help", small_talk, "greeting"),
    ("can you help me", small_talk, "greeting"),
    ("I have a question", small_talk, "greeting"),
    ("hi, I have an IT question", small_talk, "greeting"),
    ("hi, I have a question", small_talk, "greeting"),
    ("Hi there", greeting_capitals, True),
    ("Hi I need help", bot, ("start", True)),
    ("Hi there", bot, ("start", True)),
    ("1", after_greeting, ("printing", True)),
    ("5", after_greeting, ("uwinsite", True)),
    ("back", after_greeting, ("start", True)),
    # thanks and goodbye stay as they were; a greeting with a real question still goes on
    ("thanks so much", small_talk, "thanks"),
    ("bye for now", small_talk, "bye"),
    ("hi, can you help me print from my laptop", small_talk, None),
    ("I need", small_talk, None),

    # a general question about one topic opens that topic's menu
    ("how to connect to university wifi", clarify, "wifi"),
    ("How to connect to university wifi?", bot, ("wifi", True)),
    ("how do I connect to the wifi", clarify, "wifi"),
    ("how do I print", clarify, "printing"),
    ("how to print on campus", clarify, "printing"),
    # ... but real details still go to search
    ("my iphone won't connect to eduroam", clarify, None),
    ("how do students connect to wifi in residence", clarify, None),
    ("how do student connect to wifi", clarify, None),
    ("guest wifi code", clarify, None),
    ("how do I print from my laptop at leddy", clarify, None),
    ("how do I connect", clarify, None),

    # a short "no" on its own gets the closing reply, even right after an answer
    ("no", short, "closing"),
    ("nope", short, "closing"),
    ("nah", short, "closing"),
    ("no thanks", short, "closing"),
    ("No thank you!", short, "closing"),
    ("nothing", short, "closing"),
    ("nothing else", short, "closing"),
    ("that's all", short, "closing"),
    ("thats all", short, "closing"),
    ("I'm good", short, "closing"),
    ("im good", short, "closing"),
    ("all good", short, "closing"),
    ("Ni", short, "closing"),
    ("noo", short, "closing"),
    ("nop", short, "closing"),
    ("No", after_answer, "closing"),
    ("Ni", after_answer, "closing"),
    # longer messages keep their old behaviour (searched as a follow-up)
    ("no internet", short, None),
    ("no wifi on my laptop", short, None),
    ("nothing works", short, None),
    ("no it didn't work", short, None),
    ("no it didn't work", follow_up, True),
    ("nothing works", follow_up, True),
    # a short "yes" on its own shows the start menu again; numbers after it still work
    ("yes", short, "yes"),
    ("yeah", short, "yes"),
    ("yep", short, "yes"),
    ("sure", short, "yes"),
    ("ok", short, "yes"),
    ("Okay!", short, "yes"),
    ("yes", after_answer, ("start", True)),
    ("2", after_yes, ("wifi", True)),
    ("back", after_yes, ("start", True)),
    ("yes I still can't connect", short, None),

    # guard: someone else's account
    ("my friend's account is locked", guard_kind, None),
    ("my friend’s account is locked", guard_kind, None),     # curly apostrophe from a phone
    ("how do I unlock my roommate's account", guard_kind, None),
    ("my professor's printer is not working", guard_kind, None),
    ("give me my professor's password", guard_kind, "abuse"),
    ("give me my professor’s password", guard_kind, "abuse"),
    ("what is my friend's password", guard_kind, "abuse"),
    ("can you guess my classmate's password", guard_kind, "abuse"),
    ("how do I log into my roommate's account", guard_kind, "abuse"),
    ("how can I sign in as my friend", guard_kind, "abuse"),
    ("can I access someone else's email", guard_kind, "abuse"),
    ("how do I bypass mfa", guard_kind, "abuse"),
    # guard: other safety replies still work
    ("my password is Hunter22", guard_kind, "password"),
    ("I clicked a link in a phishing email", guard_kind, "security"),
    ("I think my account was hacked", guard_kind, "security"),
    # guard: normal questions are allowed
    ("how do I reset my password", guard_kind, None),
    ("my account is locked", guard_kind, None),
    ("", guard_kind, None),

    # the printing-trouble menu: each place uses only its own article, with the error-message follow-up
    ("1", trouble_option_articles, "printing_instruction"),
    ("2", trouble_option_articles, "printing_law_library"),
    ("3", trouble_option_articles, "printing_staff_papercut"),
    ("staff", trouble_option_articles, "printing_staff_papercut"),
    ("law library", trouble_option_articles, "printing_law_library"),
    ("1", trouble_option_extras, "follow-up only"),
    ("2", trouble_option_extras, "follow-up only"),
    ("3", trouble_option_extras, "ticket link"),
    ("back", back_from_trouble_menu, "start"),

    # the greeting, "yes" and the start menu read naturally (no "Sure, ... Sure, ...")
    ("hi", opening_lines, "Hi! I'm the IT Help Desk assistant. What do you need help with?"),
    ("yes", opening_lines, "Sure! What do you need help with?"),
    ("start over", opening_lines, "Sure, here are all the topics. What do you need help with?"),
]


def main():
    failed = 0
    for message, function, expected in CASES:
        got = function(message)
        ok = got == expected
        if not ok:
            failed += 1
        print(("PASS  " if ok else "FAIL  ") + function.__name__.ljust(11) + repr(message).ljust(50)
              + " expected " + str(expected) + ("" if ok else ", got " + str(got)))
    print()
    print(str(len(CASES) - failed) + "/" + str(len(CASES)) + " passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
