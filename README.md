# IT Help Desk Bot (Tier 1) - local RAG chatbot

A local chatbot for common Tier 1 IT questions: printing, Wi-Fi, scanning and copying, account sign-in and password.
Runs fully on your computer with Ollama. No external APIs, no paid services.

## Quick start
1. Install [Ollama](https://ollama.com) and Python 3.10+.
2. Download the models:
   ```
   ollama pull llama3.2:3b
   ollama pull nomic-embed-text
   ```
3. Set up and run:
   ```
   python3 -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   python rag/build_index.py
   python app/app.py
   ```
4. Open http://127.0.0.1:5000

## How a message is handled
`page -> app.py /chat -> guard.py -> router.py -> retrieve.py (+ scope check) -> model with JSON schema -> JSON reply -> page`

Every reply has the same shape:
```json
{"kind": "rag", "answer": "...", "references": [{"id": "wifi_eduroam", "title": "...", "url": "https://..."}], "follow_up": "..."}
```
`kind` is `rag`, `small_talk`, `out_of_scope`, `safety` (or `error`).

## Folders
| Path | What it does |
|---|---|
| `app/app.py` | Flask server: the page, `/health`, `/chat` (returns the JSON reply) |
| `app/pipeline.py` | Runs the steps in order and builds the reply |
| `app/guard.py` | Safety replies: shared passwords, phishing, someone else's account |
| `app/router.py` | Fixed replies without the model: small talk, history, vague topics, out of scope |
| `app/static/index.html` | Chat page: About, topic buttons, browser memory (24 h), Clear and Download |
| `common/config.py` | All settings (model, TOP_K, MIN_SCORE, history length, topics) |
| `common/ollama_client.py` | Talks to Ollama: embeddings and chat with an optional JSON schema |
| `common/prompt.py` | System prompt, JSON schema, how articles are labelled |
| `rag/knowledge/` | Articles as `.txt` (the `*_sample.txt` files are placeholders with made-up content) |
| `rag/build_index.py` | Articles -> chunks -> embeddings -> `rag/index.json` |
| `rag/retrieve.py` | Finds the best chunks and decides if a question is in scope |
| `eval/run_eval.py` | Plain model vs our bot on `eval/test_prompts.json` |
| `eval/param_test.py` | Parameter experiment (to do) |
| `tests/smoke_test.py` | End-to-end checks |
| `tests/mock_ollama.py` | Fake Ollama for testing without a model |

## Still to build (marked `TODO` in the code)
- `app/router.py`: `history_reply`, `small_talk_reply`, `clarify_reply`
- `rag/retrieve.py`: hybrid search (BM25 + embeddings)
- `common/config.py`: measure the real `MIN_SCORE`
- `eval/param_test.py`: the parameter experiment
- Real articles in `rag/knowledge/` (then delete the `*_sample.txt` files) and real test questions

## Testing without a model
```
python tests/mock_ollama.py            # terminal 1 (fake Ollama on port 11434)
python rag/build_index.py              # terminal 2
MIN_SCORE=0.2 python tests/smoke_test.py
```
The fake embeddings give lower scores than the real model, so tests with the mock use `MIN_SCORE=0.2`.
With real Ollama, just run `python tests/smoke_test.py`.

## Article format (`rag/knowledge/<topic>_<detail>.txt`)
```
# Connecting to eduroam
Source: https://<the public page>

First paragraph...

Second paragraph...
```
The file name (without `.txt`) is the id the bot cites. Use only public pages.

## Team rules
- Work on your own branch, open a pull request to `main`. Pull `main` into your branch before you push.
- Never commit `rag/index.json`, `.env` or model files.
- Run `python tests/smoke_test.py` before every pull request.
