# Team seed examples

Each team member creates their own file here, for example `training/team_seeds/dignesh.json`.
Each file is a list of examples in this format:

```json
[
  {
    "tag": "wifi",
    "articles": ["wifi_eduroam.txt"],
    "question": "wifi wont connect in the library",
    "answer": "Sorry you're stuck on the Wi-Fi. Let's try this:\n1. ...\n2. ...\nIf it still fails, contact the IT Help Desk and tell them your device, where it happens and the exact error message.\n[wifi_eduroam]"
  }
]
```

- `articles` = the file name(s) in `rag/knowledge/` that the answer is based on. Use `[]` for questions with no article.
- Write the answer the way an ideal Tier 1 helper would: one short sentence, up to 5 numbered steps, then the Help Desk line if needed.
- End every answer that uses an article with its id in square brackets: the file name without .txt, e.g. `[wifi_eduroam]`. Answers with no article have no id.
- Use ONLY facts that are in the article. Never ask for passwords. Keep answers under 120 words.
- Write 25 examples each. Run `python training/make_data.py` and `python training/check_data.py` to test your file.
