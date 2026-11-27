# University IT Help Desk Bot (Tier 1) - local RAG + fine-tuned model

Fully local. No external APIs. Runs with Ollama.

Quick start (after Ollama is installed):

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    ollama pull llama3.2:3b
    ollama pull nomic-embed-text
    python rag/build_index.py
    CHAT_MODEL=llama3.2:3b python app/app.py      # open http://127.0.0.1:5000

## Team workflow
- Roles, tasks and the schedule are in the team plan (shared link from Dignesh). `GUIDE.md` is the technical reference.
- Nobody pushes to `main` except Dignesh. Work on your branch and open a pull request:
  - `web` - Dignesh: `app/app.py`, `app/static/index.html`
  - `rag` - Person 2: `rag/`, `common/prompt.py`, `common/config.py`, `app/pipeline.py`
  - `training` - Person 3: `training/` (not `team_seeds/`), `app/guard.py`, `tests/test_router.py`
  - `eval` - Person 4: `eval/`, `docs/PRESENTATION.md`
  - everyone: your own `rag/knowledge/*.txt` articles and `training/team_seeds/<name>.json`
- Before every pull request: `python tests/smoke_test.py` must print PASS for every line.

## What is still to build (team tasks)
- Citation ids in the prompt + `check_citations` (Person 2)
- Hybrid search: BM25 + embeddings with RRF (Person 2)
- Small-talk router `is_small_talk` + `tests/test_router.py` (Person 3)
- Citation columns in the eval + `eval/score_summary.py` (Person 4)
- Sources, reply labels and usability in the web page (Dignesh)
- Real articles replacing `rag/knowledge/sample_*.txt`, and 25 seeds each (everyone)

Folders: `common/` settings and shared prompt, `rag/` articles and search, `app/` guard + web app,
`training/` data tools and Colab notebook, `eval/` comparison test, `tests/` self-checks, `docs/` presentation.
