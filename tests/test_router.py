# Checks the fixed replies in app/router.py and app/guard.py. No model or Ollama needed.
# Run from the project folder:   python tests/test_router.py
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import guard, router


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


def choice_after_wifi_menu(message):
    """Which Wi-Fi option (1-3) the message picks after the Wi-Fi menu, or None."""
    return option_number(router.menu_choice(message, WIFI_MENU), "wifi")


def choice_after_print_menu(message):
    return option_number(router.menu_choice(message, PRINT_MENU), "printing")


def choice_without_menu(message):
    return option_number(router.menu_choice(message, [{"role": "assistant", "content": "Goodbye!"}]), "wifi")


def option_number(query, topic):
    for i, (_, q, _) in enumerate(router.CLARIFY_MENUS[topic][1], start=1):
        if q == query:
            return i
    return None if query is None else "unknown"


def topic(message):
    return router.mentions_topic(message)


def guard_kind(message):
    """The kind of safety reply ('security', 'password', 'abuse'), or None if the message is allowed."""
    hit = guard.check(message)
    return hit["kind"] if hit else None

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
    ("Hey, i am having issue with wifi", clarify, "wifi"),
    ("I'm getting a problem with the printer", clarify, "printing"),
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
    ("won't come out", choice_after_print_menu, 3),
    ("3", choice_after_print_menu, 3),
    ("1", choice_without_menu, None),               # no menu before it: nothing to pick from
    ("1 and 2", choice_after_wifi_menu, None),
    ("4", choice_after_wifi_menu, None),
    ("my laptop is new", choice_after_wifi_menu, None),

    # naming a topic keeps a message in scope even with a low search score
    ("Hey, i am having issue with wifi", topic, True),
    ("my wi fi is slow", topic, True),
    ("the printer jammed", topic, True),
    ("Hi i am hungry", topic, False),
    ("who won the hockey game", topic, False),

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
