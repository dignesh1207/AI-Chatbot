# Checks that the whole pipeline works. Needs Ollama (real or tests/mock_ollama.py) running.
# Run from the project folder:   python tests/smoke_test.py
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client
from app import pipeline, guard
from app.app import app
from rag import retrieve as rag

problems = 0


def check(name, ok):
    global problems
    print(("PASS  " if ok else "FAIL  ") + name)
    if not ok:
        problems += 1


check("Ollama is reachable", len(ollama_client.list_models()) > 0)
check("index file exists (run rag/build_index.py first)", os.path.exists(config.INDEX_FILE))

chunks = rag.retrieve("how do I reset my password")
check("retrieval returns 3 chunks", len(chunks) == 3)

r = pipeline.answer("how do I connect to the wifi", model=config.BASE_MODEL)
check("pipeline gives a model answer", r["kind"] == "model" and len(r["reply"]) > 0)

r = pipeline.answer("I clicked a link in a phishing email", model=config.BASE_MODEL)
check("guard catches a security message", r["kind"] != "model")

client = app.test_client()
resp = client.post("/chat", json={"message": "how do I print", "history": []})
check("/chat streams an answer", resp.status_code == 200 and len(resp.data) > 0)
check("/chat sends X-Kind header", "X-Kind" in resp.headers)
resp = client.post("/chat", json={"message": "", "history": []})
check("/chat rejects empty message", resp.status_code == 400)
resp = client.post("/chat", json={"message": "my password is hunter2 please help"})
check("/chat blocks a shared password", resp.headers.get("X-Kind") not in (None, "model"))

print()
print("All good." if problems == 0 else str(problems) + " problem(s).")
sys.exit(1 if problems else 0)
