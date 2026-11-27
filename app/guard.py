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

ABUSE_PATTERN = re.compile(
    r"\b(professor|prof|teacher|friend|roommate|classmate|someone|somebody|boss)(?:'s|s)?\s+(?:\w+\s+)?(password|account|login)\b",
    re.I,
)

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
    text = message.lower()
    for word in SECURITY_WORDS:
        if word in text:
            return {"kind": "security", "reply": SECURITY_REPLY}
    if PASSWORD_PATTERN.search(message):
        return {"kind": "password", "reply": PASSWORD_REPLY}
    for word in ABUSE_WORDS:
        if word in text:
            return {"kind": "abuse", "reply": ABUSE_REPLY}
    if ABUSE_PATTERN.search(message):
        return {"kind": "abuse", "reply": ABUSE_REPLY}
    return None
