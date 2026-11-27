# Settings shared by every part of the project.
# You can override any of them with an environment variable, for example:
#   CHAT_MODEL=llama3.2:3b python app/app.py
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")

BASE_MODEL = os.environ.get("BASE_MODEL", "llama3.2:3b")     # the plain model from Ollama
TUNED_MODEL = os.environ.get("TUNED_MODEL", "it-helpdesk")   # the model we fine-tune
CHAT_MODEL = os.environ.get("CHAT_MODEL", TUNED_MODEL)       # the model the web app uses
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")

TOP_K = 3                                    # how many article chunks to give the model
MIN_SCORE = float(os.environ.get("MIN_SCORE", "0.45"))   # below this, we say "no article found"
MAX_HISTORY_TURNS = 6                        # how many earlier messages the app keeps
NUM_CTX = 4096                               # context window we ask Ollama for

KNOWLEDGE_DIR = os.path.join(ROOT, "rag", "knowledge")
INDEX_FILE = os.path.join(ROOT, "rag", "index.json")

# Optional protection for the demo link (leave empty for no code)
INVITE_CODE = os.environ.get("INVITE_CODE", "")
MAX_MESSAGES_PER_MINUTE = 20
