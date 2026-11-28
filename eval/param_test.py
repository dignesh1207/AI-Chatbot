# Parameter experiment: change one setting at a time and measure tokens, time and answer quality.
# Run from the project folder:   python eval/param_test.py
#
# TODO (team task):
#   1. Pick 8 questions from eval/test_prompts.json.
#   2. For each setting below, run every question through pipeline.answer(...)
#        - temperature: 0, 0.3, 1.0          -> pipeline.answer(q, temperature=t)
#        - articles sent (TOP_K): 1, 3, 5     -> set config.TOP_K before calling
#        - history sent: 0, 6, 12 messages    -> pass a made-up history list of that length
#        - model: config.CHAT_MODEL vs one other size, e.g. "llama3.2:1b"
#   3. Save prompt_tokens, output_tokens, seconds (all in reply["stats"]) and the answer
#      to eval/param_results.csv, then print one small table per setting.
