# GUIDE - University IT Help Desk Bot (Tier 1)

> Roles, branches and the day-by-day schedule are now in the team plan shared by Dignesh. Where this guide's roles or dates differ, follow the team plan. Use this file for the technical steps (install, Colab, Modelfile, evaluation, troubleshooting).

Follow the steps in order. Every step says WHO, WHAT to run, and HOW TO KNOW it worked.
Team of 4: Person 1 (Dignesh, repo owner), Person 2, 3, 4.
Everything runs locally. No OpenAI, no Anthropic, no paid service.

## Status
- Working: data creation, data checker, guard, index building, search, web app, evaluation script. `tests/mock_ollama.py` lets you test these without a model.
- Still to try on a real GPU: the Colab notebook, the GGUF export and `ollama create`. If they fail, use the fallback in Step 8.
- The 9 `rag/knowledge/sample_*.txt` articles are placeholders with made-up content. Replace them with real public university pages (Step 3).

## Schedule (today Wed Nov 25 -> present Thu Dec 3)
| Day | Goal |
|---|---|
| Wed Nov 25 | Steps 1-2 (everyone installs, repo set up) |
| Thu Nov 26 | Step 3 (articles) and start Step 4 (seeds) |
| Fri Nov 27 | Team meeting: merge, Step 5-6, agree who trains |
| Sat Nov 28 | Step 7-8 (train on Colab) |
| Sun Nov 29 | Step 9-10 (load into Ollama, run the app) |
| Mon Nov 30 | Step 11 (evaluation + blind scoring) |
| Tue Dec 1 | Step 12 (slides, demo recording) |
| Wed Dec 2 | Rehearse, fix, buffer day |
| Thu Dec 3 | Present |
If the due date is earlier than Thu Dec 3, drop Step 11's blind scoring to 10 questions and skip the 1B test.

## Who does what (everyone touches everything)
- Everyone: install (Step 1), 5 real articles (Step 3), 25 seeds (Step 4), blind-score the answers (Step 11), one part of the slides (Step 12).
- Person 1: repo, merging, Step 5-6. Person 2: Colab training (Step 7-8). Person 3: Ollama load + app (Step 9-10). Person 4: evaluation (Step 11).
- Swap roles for the backup: Person 3 must also be able to run the Colab notebook, and Person 2 must also be able to run the app.

---

## Step 1 - Install (everyone, 20 min)
1. Install Ollama from ollama.com. Check: `ollama --version`.
2. Install Python 3.10+. Check: `python3 --version`.
3. Download the models:
```
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```
8 GB laptops: 3B works but is slow; if it is too slow, use `llama3.2:1b` (set `BASE_MODEL=llama3.2:1b`).

## Step 2 - Put the project in the repo (Person 1, then everyone)
Person 1 unzips the project and pushes it to a new GitHub repo (or a new folder in the existing repo):
```
cd it-helpdesk-bot
git init
git add .
git commit -m "Initial IT helpdesk bot"
git branch -M main
git remote add origin https://github.com/<you>/it-helpdesk-bot.git
git push -u origin main
```
Everyone else:
```
git clone https://github.com/<you>/it-helpdesk-bot.git
cd it-helpdesk-bot
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
Each person works on their own branch: `git checkout -b yourname`. Push the branch and open a pull request. Never commit `.gguf` files or `rag/index.json` (the `.gitignore` already blocks them).

Check it works (no training needed yet, uses the sample articles and the plain model):
```
python rag/build_index.py
CHAT_MODEL=llama3.2:3b python app/app.py
```
Open http://127.0.0.1:5000 and ask "how do I connect to wifi". You should get an answer and a "Sources" line.

## Step 3 - Collect the real articles (everyone, 5 articles each = 20)
Use ONLY public pages (the university IT Services website / knowledge base pages that anyone can open). Do not copy anything that needs a login, tickets, or private staff notes.
1. Pick topics: wifi, password reset, MFA, VPN, printing, email, software, lab accounts, Help Desk hours/contact, plus extras (Teams/Zoom, Brightspace/LMS, student card, remote access...). Split them so nobody overlaps.
2. For each page create a file in `rag/knowledge/`, for example `wifi_eduroam.txt`:
```
# Connecting to Campus Wi-Fi
Source: https://<the real public URL>

First paragraph copied or shortened from the page.

Second paragraph...
```
Rules: first line `# Title`, second line `Source: ...`, a blank line, then paragraphs separated by blank lines. Keep each file under about 400 words; split long pages into several files. Fix the steps to be plain text (no menus/images).
3. When the team has the real articles, delete the samples: `rm rag/knowledge/sample_*.txt`.
4. Rebuild the index: `python rag/build_index.py`.
5. Test the search: `python rag/retrieve.py "I forgot my password"`. The right article should be first. Note the score. If right answers score below 0.45 and wrong ones are lower, set `MIN_SCORE` lower in `common/config.py`; if unrelated questions still match, raise it.
Done when: at least 18 real articles, and 10 test questions find the right article in the top 3.

## Step 4 - Write the training seeds (everyone, 25 each = 100)
Read `training/team_seeds/README.md`. Create `training/team_seeds/<yourname>.json`.
- Each seed = one question + the ideal Tier 1 answer, based ONLY on one of your articles.
- Mix: ~15 how-to questions, ~4 unclear questions (the answer asks ONE question back), ~3 questions with no article (answer says contact the Help Desk), ~3 off-topic (answer says IT questions only).
- Vary the wording: typos, short messages, angry messages.
- Never ask for passwords. Answers under 120 words. Use the same style: one short sentence, up to 5 numbered steps, then the Help Desk line if needed.
Check your file: `python training/make_data.py` then `python training/check_data.py`. It must say "OK to train."
Note: the 33 built-in seeds describe the invented SAMPLE articles. When you delete the sample files they are skipped automatically, so your 100 team seeds become the training data. (Optional: keep the sample files only if you want those extras.)

## Step 5 - Merge (Person 1, at the Friday meeting)
Merge everyone's pull request. Then:
```
python training/make_data.py
python training/check_data.py
```
Result files: `training/data/train.jsonl` and `training/data/valid.jsonl`. Commit them (they are small and the trainer needs them). Aim for 100+ seeds -> about 180+ training examples. More seeds = better; quality matters more than quantity.

## Step 6 - Update the test prompts (Person 4)
Open `eval/test_prompts.json`. For each of the 20 tests: change `expected_article` to a REAL file name, and `must_include` to words a good answer must contain (a group = any one of these words). Add 5 tests on questions that are NOT in the seeds. Do not put test questions into the seeds.

## Step 7 - Train on Colab (Person 2)
1. Open colab.research.google.com -> Upload -> `training/train.ipynb`.
2. Runtime -> Change runtime type -> T4 GPU.
3. Run cells in order. When asked, upload `train.jsonl` and `valid.jsonl`.
4. First time: change the model name to `unsloth/Llama-3.2-1B-Instruct` for a 5-minute test run to see everything works. Then run the 3B.
5. Watch the validation loss in the training table. If it rises while training loss falls, lower `num_train_epochs` to 2.
Expected: 3B with ~200 examples takes roughly 10-20 minutes on a T4 (estimate, not measured). Free Colab can disconnect: keep the tab open, and do not run it at the last minute.
Colab sessions cannot be shared. One person trains and shares the downloaded file. Teammates can also train their own copy using the same two data files.


## Step 7b - Mac alternative to Colab (Apple silicon only)
Unsloth does not run on a Mac. Apple's `mlx-lm` can do LoRA on the Mac GPU. Try 1B first (8 GB Macs: close other apps).
```
pip install mlx-lm
mlx_lm.lora --model mlx-community/Llama-3.2-1B-Instruct-4bit --train --data training/data --iters 300 --batch-size 1
mlx_lm.fuse --model mlx-community/Llama-3.2-1B-Instruct-4bit --adapter-path adapters --save-path fused_model --de-quantize
echo "FROM ./fused_model" > Modelfile
ollama create it-helpdesk -f Modelfile
ollama run it-helpdesk "hello"
```
Validation loss should go down during training. If `ollama create` refuses the folder, convert it to GGUF with llama.cpp first. Do not commit `adapters/` or `fused_model/`.

## Step 8 - Export (Person 2)
The last notebook cells create `gguf_out` and download `gguf_out.zip`. Check: the zip contains a `.gguf` file and a `Modelfile`.
If the export cell fails (common: out of disk or Unsloth version changes): read the error, update with `!pip install -U unsloth`, restart the runtime and run again. FALLBACK (guaranteed to work): skip fine-tuning for the demo. Use the plain model with the rules + RAG (`CHAT_MODEL=llama3.2:3b`) and report honestly that version B is the final system and version C was attempted. A bot with RAG + rules + guard still meets most of the project; say what failed in the slides.

## Step 9 - Load the model into Ollama (Person 3 or whoever has the zip)
1. Unzip `gguf_out.zip`. Open the `Modelfile` Unsloth wrote.
2. Keep its `TEMPLATE` and `PARAMETER stop` lines exactly. Make sure `FROM` points to the `.gguf` file name in the same folder. Add:
```
PARAMETER temperature 0.3
PARAMETER num_ctx 4096
```
Do NOT add a `SYSTEM` line (the app sends the rules).
3. Run in that folder: `ollama create it-helpdesk -f Modelfile`
4. Check: `ollama list` shows `it-helpdesk`. Try `ollama run it-helpdesk "hello"`.
The model file is big (about 2 GB): share it with the team by USB, university cloud storage or a school Google Drive, not by git.

## Step 10 - Run the app (Person 3)
```
python rag/build_index.py
python app/app.py                         # uses it-helpdesk by default
```
Open http://127.0.0.1:5000. Try: a how-to question, an unclear one ("it doesn't work"), "I clicked a link in a phishing email" (fixed security reply), "what's the capital of France" (refuses), and a message with a password in it (blocked).
Self-check (works with real Ollama too): `python tests/smoke_test.py` - everything should say PASS.
Demo to others on the same Wi-Fi is optional: do not expose the app to the internet. If you must, set `INVITE_CODE=somecode` and keep the host private.

## Step 11 - Evaluation (Person 4, then everyone)
```
python eval/run_eval.py
```
This compares A (plain base model), B (base + rules + RAG + guard), C (fine-tuned + rules + RAG + guard). It writes `eval/results.csv`, `eval/blind_sheet.csv` and `eval/blind_key.csv`. It takes a while on a laptop (3 versions x 20+ questions); use `--limit 5` first.
Blind scoring: give each person a copy of `blind_sheet.csv` (do NOT show `blind_key.csv`). Each person scores every answer 1-5 for correct, clear, style, scope. Then Person 4 averages scores per version using the key, and adds the auto-pass counts and the retrieval hit rate that the script prints.
If C is not better than B, say so. A small honest result is better than a made-up one.

## Step 12 - Presentation (everyone)
Use `docs/PRESENTATION.md` as the outline. Record a 1-minute screen video of the demo as a backup. Put in: architecture picture, results table, 2 good and 2 bad answers, limits, who did what.

## Troubleshooting
- "Cannot reach Ollama": start the Ollama app, or run `ollama serve`.
- "search index is missing": run `python rag/build_index.py`.
- Slow answers: use `llama3.2:1b`, or close other apps. First answer is always slower.
- Answers ignore the articles: check `python rag/retrieve.py "question"`; fix articles or MIN_SCORE.
- Model repeats or never stops: the Modelfile `TEMPLATE`/`stop` lines were changed. Use the exact ones Unsloth wrote.
- Guard blocks too much (e.g. "my friend's account is locked" is blocked): known limit. Edit `ABUSE_PATTERN` in `app/guard.py`.
- Merge conflicts in `training/data/`: regenerate with `python training/make_data.py` instead of merging by hand.
