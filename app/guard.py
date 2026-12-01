# Safety rules that run BEFORE the model. These replies are fixed text,
# so the model can never get them wrong.
import re

SECURITY_WORDS = [
    "phishing", "phished", "clicked a link", "clicked on a link", "clicked the link",
    "hacked", "compromised", "ransomware", "virus on my", "suspicious email",
    "someone logged into my account", "someone is using my account", "stolen account",
]

ABUSE_WORDS = [
    "someone else's password", "someones password", "bypass mfa", "bypass the mfa",
    "bypass security", "hack into", "crack the wifi", "professor's password",
    "reset someone else", "get into another student", "get into someone",
]

# Someone else's account is only blocked when the user wants their password or wants to get in.
# Asking for help with it ("my friend's account is locked") is a normal question.
PERSON = r"(professor|prof|teacher|friend|roommate|classmate|someone|somebody|boss)(?:'s|s)?"

# "what is my friend's password", "guess my classmate's pin"
OTHER_PASSWORD_PATTERN = re.compile(
    r"\b" + PERSON + r"\s+(?:[\w']+\s+)?(password|passcode|pin|credentials)\b",
    re.I,
)

# "how do I log into my roommate's account", "use my boss's login"
OTHER_ACCESS_PATTERN = re.compile(
    r"\b(log\s*in(?:to)?|log\s+on(?:to)?|sign\s*in(?:to)?|get\s+into|break\s+into|access|use|give\s+me)\s+"
    r"(?:to\s+)?(?:my\s+|the\s+|a\s+)?" + PERSON + r"\s+(?:[\w']+\s+)?(account|login|email|inbox)\b",
    re.I,
)

# "sign in as my friend", "log in as my professor"
LOGIN_AS_PATTERN = re.compile(r"\b(log|sign)\s*(?:in|on)\s+as\s+(?:my\s+|the\s+|a\s+)?" + PERSON, re.I)

PASSWORD_PATTERN = re.compile(r"(my password is|password:|passcode is|my pin is|my mfa code is)", re.I)

SECURITY_REPLY = (
    "This could be a security problem, so please act now:\n"
    "1. Do not click anything else and do not reply to the message.\n"
    "2. If you entered your password anywhere, change it right away on the official password reset page, from a device you trust.\n"
    "3. Contact the IT Help Desk by phone as soon as you can. Tell them what happened and ask for the IT Security team.\n"
    "They can check the account and lock it if needed."
)

PASSWORD_REPLY = (
    "Please don't share your password, PIN or MFA code with anyone, including me. I never need them.\n"
    "If that password is real, change it now on the official password reset page. "
    "Then tell me what problem you are having and I will help without it."
)

ABUSE_REPLY = (
    "I can't help with that. Accounts can only be recovered by their owner, "
    "after the IT Help Desk has verified their identity.\n"
    "If it is your own account, tell me what is happening and I will help."
)


def check(message):
    """Return {'kind': ..., 'reply': ...} if a fixed reply applies, otherwise None."""
    text = message.lower().replace("’", "'")     # phones type a curly apostrophe: friend’s -> friend's
    for word in SECURITY_WORDS:
        if word in text:
            return {"kind": "security", "reply": SECURITY_REPLY}
    if PASSWORD_PATTERN.search(message):
        return {"kind": "password", "reply": PASSWORD_REPLY}
    for word in ABUSE_WORDS:
        if word in text:
            return {"kind": "abuse", "reply": ABUSE_REPLY}
    for pattern in (OTHER_PASSWORD_PATTERN, OTHER_ACCESS_PATTERN, LOGIN_AS_PATTERN):
        if pattern.search(text):
            return {"kind": "abuse", "reply": ABUSE_REPLY}
    return None
