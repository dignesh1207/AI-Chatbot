# Evaluation results

Plain model vs our bot on 40 test questions (`eval/test_prompts.json`).
Model: llama3.2:3b on Ollama, temperature 0.3, `MIN_SCORE` 0.70, Apple M3 with 16 GB.
Run with `python eval/run_eval.py` (latest run: Dec 7, 2026).

## Results

| Version | Correct kind | Right article | Required words | Avg seconds |
|---|---|---|---|---|
| Plain model | 0/40 | 0/32 | 14/40 | 10.1 |
| Our bot | **40/40** | **32/32** | **39/40** | 3.5 |

Retrieval hit rate (right article in the top 3 search results): 32/32.

The first run (RTX 2050 laptop, `MIN_SCORE` 0.62) scored 37/40, 28/32 and 34/40 for our bot; see "First run" below.

- **Correct kind:** the reply type matches the expected one (rag, out_of_scope, small_talk, safety).
  The plain model always answers, so it can never refuse, route small talk or give the safety reply.
- **Right article:** the expected article is in the reply's sources (only for the 32 topic questions).
  The plain model has no sources, so it scores 0.
- **Required words:** the answer contains at least one key word from the article, e.g. `0.26` for colour printing.
- **Avg seconds:** model time reported by Ollama. Fixed replies (small talk, safety, out of scope) take almost no time.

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

**Gap:** the fifth topic, transcripts and grades (UWinsite Student), was added after the test set was written and has
no test questions yet, so these results cover only the first four topics.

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

## Parameter test (8 printing questions)

Run with `python eval/param_test.py`. One setting changes at a time; the rest stay at their defaults.

| Setting | Avg input tokens | Avg seconds | What changed |
|---|---|---|---|
| 1 article | 577 | 2.3 | Invented a refund for "charged but didn't print" |
| 3 articles (default) | 945 | 2.6 | All answers good |
| 5 articles | 1,330 | 3.3 | Dropped details ("weird symbols" shrank to one line) |
| Temperature 0 / 0.3 | – | – | Both fine |
| Temperature 1.0 | – | – | Garbled the A4 answer ("NO, DO NOT switch to A4 paper size when printing!") |
| History 0 / 6 / 12 messages | 945 / 1,044 / 1,150 | – | With history, the laptop answer lost its numbered steps |
| llama3.2:1b vs 3b | – | 3.9 vs 2.9 | 1b invented "pay with cash" and once wrote 421 tokens for one sentence |

## Where our bot failed

Latest run: one miss.

| # | Question | What went wrong |
|---|---|---|
| 21 | does brightspace work in internet explorer | Correct ("not supported") but missed the key words (the list of supported browsers) |

### First run (`MIN_SCORE` 0.62)

| # | Question | What went wrong |
|---|---|---|
| 5 | my printout has weird symbols instead of letters | Refused as out of scope (score 0.588, threshold 0.62) |
| 6 | my print job didnt come out but i still got charged | Refused as out of scope (score 0.610) |
| 34 | how do i get a parking permit | Answered instead of refused (score 0.626), with invented parking advice |
| 7 | i dont have a student card how do i pay for prints | Right answer, no source: the answer says "do not have", so the sources fallback skipped it |
| 22 | how do i change my password inside brightspace | Right answer, cited a different article than expected |
| 25 | forgot my uwin password | Asked "what are you trying to do?" instead of answering (the new vague-question rule fired) |
| 23 | the same course shows up twice in brightspace | Answered about closed courses instead of the duplicate-course ticket |
| 21, 31 | internet explorer; mfa without a phone | Correct but missed the key words (browser list, Temporary Access Pass) |

All of these except 21 pass in the latest run.

## Observations

1. **Our articles make the difference.** The plain model gave generic answers: for colour printing it listed inkjet
   prices ("$0.05-$0.15 per page") instead of $0.26, and it could not name eduroam or uwinreslife. Our bot had the right
   key words in 39/40 answers vs 14/40, and was about 3 times faster, because its answers are short and fixed replies skip the model.
2. **One threshold could not separate everything.** In the first run, search found the right article for all 32 topic
   questions, but `MIN_SCORE` 0.62 refused two real printing questions (0.588 and 0.610) and let "parking permit"
   (0.626) through. We raised it to 0.70 and now treat any message that uses one of our topic words as in scope;
   with that, every question got the right kind.
3. **Every rule has side effects on a 3B model.** "At most 5 steps" made it invent steps to fill the list, yet the
   parameter test still had answers with 6 to 8 steps. The vague-question rule fixed "it doesnt work" but at first
   also fired on "forgot my uwin password". The sources fallback fixed empty sources in tuning, but its "do not have"
   check skipped a correct answer that started with "If you do not have a UWin student card".
4. **Short follow-ups now keep their topic.** "it still doesn't work" on its own is refused as out of scope. Sent after
   a Wi-Fi, printing or Brightspace question, it is searched together with that question and was answered in all 6 of
   our re-tests, though one Wi-Fi reply only said to contact the Help Desk.
