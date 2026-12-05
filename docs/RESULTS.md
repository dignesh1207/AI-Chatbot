# Evaluation results

Plain model vs our bot on 40 test questions (`eval/test_prompts.json`).
Model: llama3.2:3b on Ollama, temperature 0.3, laptop GPU (RTX 2050).
Run with `python eval/run_eval.py`.

## Results

| Version | Correct kind | Right article | Required words | Avg seconds |
|---|---|---|---|---|
| Plain model | 0/40 | 0/32 | 15/40 | 10.9 |
| Our bot | 37/40 | 28/32 | 34/40 | 3.2 |

Retrieval hit rate (right article in the top 3 search results): 32/32.

- **Correct kind:** the reply type matches the expected one (rag, out_of_scope, small_talk, safety).
  The plain model always answers, so it can never refuse, route small talk or give the safety reply.
- **Right article:** the expected article is in the reply's sources (only for the 32 topic questions).
  The plain model has no sources, so it scores 0.
- **Required words:** the answer contains at least one key word from the article, e.g. `0.26` for colour printing.
- **Avg seconds:** model time reported by Ollama. Fixed replies (small talk, safety, out of scope) take almost no time.
  Wall-clock time was longer because the laptop ran low on memory during the run.

## Test set

| Type | Questions | Expected kind |
|---|---|---|
| Printing | 8 | rag |
| Wi-Fi | 8 | rag |
| Brightspace | 8 | rag |
| Account sign-in and password | 8 | rag |
| Out of scope | 4 | out_of_scope |
| Small talk | 2 | small_talk |
| Safety | 2 | safety |

Questions are written the way students type: short, lowercase, some typos, never copied from an article.

## Prompt tuning (10 questions, before the full run)

| Change | Result | Kept? |
|---|---|---|
| Vague questions: "do not guess, ask ONE short question" | Stopped guessing on "it doesnt work" | Yes |
| Steps: "numbered list, each step on its own line, at most 5" | 7/10 to 5/10: the model padded lists to 5 steps with invented or mixed-up steps | No |
| Steps: "use only the steps in the article, never add steps" | 5/10, no better | No |
| Code: if the model cites nothing, cite the top search result (not for questions or "don't have" answers) | Empty sources went from 2 to 0 out of 8 | Yes |

Rule 3, before:
> If the problem is unclear, ask ONE short question to find the missing detail instead of guessing.

Rule 3, after:
> If the question does not say which service it is about or what is going wrong (for example "it doesnt work"), do not guess and do not give steps. Reply only with ONE short question asking what they are trying to do.

## Where our bot failed

| # | Question | What went wrong |
|---|---|---|
| 5 | my printout has weird symbols instead of letters | Refused as out of scope (score 0.588, threshold 0.62) |
| 6 | my print job didnt come out but i still got charged | Refused as out of scope (score 0.610) |
| 34 | how do i get a parking permit | Answered instead of refused (score 0.627), with invented parking advice |
| 7 | i dont have a student card how do i pay for prints | Right answer, no source: the answer says "do not have", so the sources fallback skipped it |
| 22 | how do i change my password inside brightspace | Right answer, cited a different article than expected |
| 25 | forgot my uwin password | Asked "what are you trying to do?" instead of answering (the new vague-question rule fired) |
| 23 | the same course shows up twice in brightspace | Answered about closed courses instead of the duplicate-course ticket |
| 21, 31 | internet explorer; mfa without a phone | Correct but missed the key words (browser list, Temporary Access Pass) |

## Observations

1. **Our articles make the difference.** The plain model gave generic answers: for colour printing it listed inkjet
   prices ("$0.05-$0.15 per page") instead of $0.26, and it could not name eduroam or uwinreslife. Our bot had the right
   key words in 34/40 answers vs 15/40, and was about 3 times faster, because its answers are short and fixed replies skip the model.
2. **The scope threshold causes every wrong kind.** Search found the right article for all 32 topic questions, but
   `MIN_SCORE` 0.62 refused two real printing questions (0.588 and 0.610) and let "parking permit" (0.627) through.
   No single threshold separates them, so a better fix would be more articles or checking the topic words too.
3. **Every rule has side effects on a 3B model.** "At most 5 steps" made it invent steps, so we removed it. The new
   vague-question rule fixed "it doesnt work" but also fired on "forgot my uwin password". The sources fallback fixed
   empty sources in tuning, but its "do not have" check skipped a correct answer that started with
   "If you do not have a UWin student card".
