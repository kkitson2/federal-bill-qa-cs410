# Answer evaluation

30 questions; hybrid search; five sources; qwen3:8b + bespoke-minicheck.

Completed: 30. Errors: 0.

Automated measures, not human accuracy or citation precision/recall:
- Citation coverage: sentences with a citation / all parsed sentences.
- Valid citation rate: in-range citation references / all references (counted per sentence).
- Sentence support: checker-supported sentences / all sentences in completed answers.
- Empty denominators are n/a. Uncited sentences stay in the support denominator.

Overall: coverage 89.5%; valid citations 98.6%; sentence support 76.3%.

| Question | Status | Coverage | Valid citations | Support | Seconds |
|---|---|---|---|---|---|
| Q01 | ok | 100.0% | 100.0% | 100.0% | 48.0 |
| Q02 | ok | 100.0% | 100.0% | 100.0% | 46.1 |
| Q03 | ok | 50.0% | 100.0% | 0.0% | 39.7 |
| Q04 | ok | 100.0% | 100.0% | 100.0% | 40.2 |
| Q05 | ok | 100.0% | 100.0% | 100.0% | 28.6 |
| Q06 | ok | 50.0% | 100.0% | 25.0% | 36.4 |
| Q07 | ok | 100.0% | 100.0% | 100.0% | 39.1 |
| Q08 | ok | 100.0% | 100.0% | 100.0% | 42.7 |
| Q09 | ok | 100.0% | 100.0% | 100.0% | 38.8 |
| Q10 | ok | 66.7% | 100.0% | 33.3% | 46.2 |
| Q11 | ok | 100.0% | 100.0% | 100.0% | 49.9 |
| Q12 | ok | 100.0% | 100.0% | 100.0% | 25.3 |
| Q13 | ok | 100.0% | 50.0% | 0.0% | 23.1 |
| Q14 | ok | 100.0% | 100.0% | 50.0% | 51.1 |
| Q15 | ok | 100.0% | 100.0% | 100.0% | 37.5 |
| Q16 | ok | 100.0% | 100.0% | 100.0% | 31.8 |
| Q17 | ok | 66.7% | 100.0% | 66.7% | 32.4 |
| Q18 | ok | 100.0% | 100.0% | 100.0% | 21.4 |
| Q19 | ok | 66.7% | 100.0% | 66.7% | 35.0 |
| Q20 | ok | 100.0% | 100.0% | 100.0% | 32.8 |
| Q21 | ok | 100.0% | 100.0% | 75.0% | 35.4 |
| Q22 | ok | 100.0% | 100.0% | 100.0% | 34.1 |
| Q23 | ok | 50.0% | 100.0% | 0.0% | 30.2 |
| Q24 | ok | 100.0% | 100.0% | 100.0% | 35.6 |
| Q25 | ok | 100.0% | 100.0% | 66.7% | 44.2 |
| Q26 | ok | 75.0% | 100.0% | 75.0% | 43.2 |
| Q27 | ok | 100.0% | 100.0% | 100.0% | 37.6 |
| Q28 | ok | 100.0% | 100.0% | 100.0% | 33.1 |
| Q29 | ok | 100.0% | 100.0% | 66.7% | 47.8 |
| Q30 | ok | 100.0% | 100.0% | 100.0% | 35.9 |

Exact answers, selected evidence, full sources, and verdicts are in `answer_details.jsonl`.
The 30 questions are a small development set, not a held-out benchmark. Model checks do not establish legal correctness or completeness.
