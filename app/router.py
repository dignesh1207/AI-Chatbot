# Decides which messages get a fixed reply instead of going to the model.
# Every function returns a reply string, or None to let the message continue.
from common import config


def history_reply(message):
    """If the user asks to delete/clear/forget their chat, explain the Clear chat button.

    TODO (team task): detect these requests. The model never deletes history.
    """
    return None


def small_talk_reply(message):
    """Short greetings, thanks or goodbyes ("hi", "thanks!", "bye") get a friendly fixed reply.

    TODO (team task): detect small talk (4 words or fewer) and return a fitting reply.
    """
    return None


def clarify_reply(message):
    """A message that names only a topic ("I need help with printing") gets one question with options.

    TODO (team task): detect topic-only messages and return a clarifying question.
    """
    return None


def out_of_scope_reply():
    """Reply for questions outside our topics."""
    return ("Sorry, I can only help with these topics: " + ", ".join(config.TOPICS)
            + ". For anything else, please contact the IT Help Desk.")
