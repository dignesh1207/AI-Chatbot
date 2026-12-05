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
    # details present, or more than one topic, goes on to the model
    ("my print job is stuck in the queue", clarify, None),
    ("how do I print from my laptop", clarify, None),
    ("wifi keeps disconnecting on my phone", clarify, None),
    ("I can't sign in", clarify, None),
    ("printing and wifi", clarify, None),
    ("my course is not showing up in brightspace", clarify, None),
    ("", clarify, None),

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
