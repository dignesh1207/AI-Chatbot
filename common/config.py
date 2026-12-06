# Settings shared by every part of the project.
# Any of them can be changed with an environment variable, for example:
#   TEMPERATURE=1.0 python app/app.py
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "llama3.2:3b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")

TEMPERATURE = float(os.environ.get("TEMPERATURE", "0.3"))
NUM_CTX = int(os.environ.get("NUM_CTX", "4096"))      # context window we ask Ollama for
# Longest reply the model may write, in tokens. Answers average ~90 and the longest seen was ~200; the cap stops
# the rare reply that never ends (in JSON mode a small model can keep writing spaces until the request times out).
NUM_PREDICT = int(os.environ.get("NUM_PREDICT", "500"))
CHAT_TIMEOUT = int(os.environ.get("CHAT_TIMEOUT", "90"))   # seconds to wait for one reply

TOP_K = int(os.environ.get("TOP_K", "3"))              # how many article chunks the model gets
# A message that uses none of our topic words (router.SCOPE_WORDS) needs at least this search score.
# Topic-word messages are always in scope. 0.70 sits above every off-topic test question we tried
# (highest: "how do i book a study room", 0.671); the old 0.62 let "parking permit" (0.626) through.
MIN_SCORE = float(os.environ.get("MIN_SCORE", "0.70"))
REF_MARGIN = float(os.environ.get("REF_MARGIN", "0.05"))  # sources must score within this of the best chunk
KEEP_ALIVE = os.environ.get("KEEP_ALIVE", "30m")      # how long Ollama keeps a model loaded after a request
MAX_HISTORY = int(os.environ.get("MAX_HISTORY", "6"))  # earlier messages sent with a question

# The only topics the bot helps with. Shown on the website and in the out-of-scope reply.
TOPICS = ["Printing", "Wi-Fi", "Brightspace", "Account sign-in and password", "Transcripts and grades (UWinsite Student)"]

KNOWLEDGE_DIR = os.path.join(ROOT, "rag", "knowledge")
INDEX_FILE = os.path.join(ROOT, "rag", "index.json")

MAX_MESSAGES_PER_MINUTE = 20
