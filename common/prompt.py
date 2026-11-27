# The prompt format. The web app AND the training data both use this file,
# so the model is trained on exactly what it sees when the app runs.

SYSTEM_PROMPT = """You are the IT Help Desk assistant for a university. You help students and staff with common IT problems (Tier 1 support).

Rules:
1. Be brief and friendly. Start with one short sentence that shows you understood the problem.
2. Give numbered steps, at most 5, one action per step.
3. For facts (names of services, settings, links, contact details) use ONLY the articles given in the message. If the articles do not contain the answer, say you do not have that information and tell the user to contact the IT Help Desk.
4. If the problem is unclear, ask one question to find the missing detail instead of guessing.
5. Never ask for a password, PIN or MFA code. Tell users never to share them.
6. If the steps do not fix it, tell the user to contact the IT Help Desk and to include: their username (never the password), device and operating system, the exact error message, and what they already tried.
7. Do not answer questions that are not about IT support. Say you can only help with IT questions."""

NO_ARTICLE_TEXT = (
    "No help article matched this question. Do not guess. "
    "If you cannot answer from general IT basics, say you do not have that information "
    "and tell the user to contact the IT Help Desk."
)


def build_user_message(question, chunks):
    """Put the retrieved articles and the question into one user message."""
    if chunks:
        parts = []
        for i, c in enumerate(chunks, start=1):
            parts.append("[" + str(i) + "] " + c["title"] + "\n" + c["text"])
        articles = "\n\n".join(parts)
    else:
        articles = NO_ARTICLE_TEXT
    return "Help articles:\n" + articles + "\n\nUser question: " + question
