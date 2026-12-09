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
| Q01 | ok | 100.0% | 100.0% | 100.0% | 47.9 |
| Q02 | ok | 100.0% | 100.0% | 100.0% | 45.3 |
| Q03 | ok | 50.0% | 100.0% | 0.0% | 40.4 |
| Q04 | ok | 100.0% | 100.0% | 100.0% | 41.2 |
| Q05 | ok | 100.0% | 100.0% | 100.0% | 29.9 |
| Q06 | ok | 50.0% | 100.0% | 25.0% | 37.7 |
| Q07 | ok | 100.0% | 100.0% | 100.0% | 45.5 |
| Q08 | ok | 100.0% | 100.0% | 100.0% | 45.1 |
| Q09 | ok | 100.0% | 100.0% | 100.0% | 39.8 |
| Q10 | ok | 66.7% | 100.0% | 33.3% | 47.5 |
| Q11 | ok | 100.0% | 100.0% | 100.0% | 51.7 |
| Q12 | ok | 100.0% | 100.0% | 100.0% | 26.0 |
| Q13 | ok | 100.0% | 50.0% | 0.0% | 23.8 |
| Q14 | ok | 100.0% | 100.0% | 50.0% | 53.2 |
| Q15 | ok | 100.0% | 100.0% | 100.0% | 38.4 |
| Q16 | ok | 100.0% | 100.0% | 100.0% | 31.5 |
| Q17 | ok | 66.7% | 100.0% | 66.7% | 32.6 |
| Q18 | ok | 100.0% | 100.0% | 100.0% | 21.2 |
| Q19 | ok | 66.7% | 100.0% | 66.7% | 34.5 |
| Q20 | ok | 100.0% | 100.0% | 100.0% | 32.5 |
| Q21 | ok | 100.0% | 100.0% | 75.0% | 37.6 |
| Q22 | ok | 100.0% | 100.0% | 100.0% | 35.9 |
| Q23 | ok | 50.0% | 100.0% | 0.0% | 31.5 |
| Q24 | ok | 100.0% | 100.0% | 100.0% | 38.8 |
| Q25 | ok | 100.0% | 100.0% | 66.7% | 44.3 |
| Q26 | ok | 75.0% | 100.0% | 75.0% | 42.2 |
| Q27 | ok | 100.0% | 100.0% | 100.0% | 37.1 |
| Q28 | ok | 100.0% | 100.0% | 100.0% | 32.7 |
| Q29 | ok | 100.0% | 100.0% | 66.7% | 48.4 |
| Q30 | ok | 100.0% | 100.0% | 100.0% | 36.3 |

Exact answers, selected evidence, full sources, and verdicts are in `answer_details.jsonl`.
The 30 questions are a small development set, not a held-out benchmark. Model checks do not establish legal correctness or completeness.
