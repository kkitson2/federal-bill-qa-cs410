# Answer evaluation

30 questions; hybrid search; five sources; qwen3:8b + bespoke-minicheck.

Completed: 30. Errors: 0.

Automated measures, not human accuracy or citation precision/recall:
- Citation coverage: sentences with a citation / all parsed sentences.
- Valid citation rate: in-range citation references / all references (counted per sentence).
- Sentence support: checker-supported sentences / all sentences in completed answers.
- Empty denominators are n/a. Uncited sentences stay in the support denominator.

Overall: coverage 88.0%; valid citations 98.7%; sentence support 72.0%.

| Question | Status | Coverage | Valid citations | Support | Seconds |
|---|---|---|---|---|---|
| Q01 | ok | 100.0% | 100.0% | 100.0% | 48.3 |
| Q02 | ok | 66.7% | 100.0% | 66.7% | 48.5 |
| Q03 | ok | 50.0% | 100.0% | 0.0% | 41.4 |
| Q04 | ok | 100.0% | 100.0% | 100.0% | 39.1 |
| Q05 | ok | 100.0% | 100.0% | 100.0% | 32.0 |
| Q06 | ok | 100.0% | 100.0% | 0.0% | 52.0 |
| Q07 | ok | 100.0% | 100.0% | 100.0% | 42.3 |
| Q08 | ok | 100.0% | 100.0% | 100.0% | 43.4 |
| Q09 | ok | 100.0% | 100.0% | 100.0% | 40.9 |
| Q10 | ok | 66.7% | 100.0% | 33.3% | 48.7 |
| Q11 | ok | 100.0% | 100.0% | 100.0% | 41.8 |
| Q12 | ok | 100.0% | 100.0% | 100.0% | 27.1 |
| Q13 | ok | 100.0% | 50.0% | 0.0% | 24.7 |
| Q14 | ok | 100.0% | 100.0% | 50.0% | 52.2 |
| Q15 | ok | 100.0% | 100.0% | 100.0% | 40.9 |
| Q16 | ok | 100.0% | 100.0% | 100.0% | 36.2 |
| Q17 | ok | 100.0% | 100.0% | 100.0% | 43.2 |
| Q18 | ok | 100.0% | 100.0% | 100.0% | 24.0 |
| Q19 | ok | 66.7% | 100.0% | 66.7% | 38.0 |
| Q20 | ok | 100.0% | 100.0% | 100.0% | 34.8 |
| Q21 | ok | 66.7% | 100.0% | 33.3% | 41.5 |
| Q22 | ok | 100.0% | 100.0% | 100.0% | 41.2 |
| Q23 | ok | 50.0% | 100.0% | 0.0% | 32.2 |
| Q24 | ok | 100.0% | 100.0% | 100.0% | 50.3 |
| Q25 | ok | 66.7% | 100.0% | 33.3% | 46.6 |
| Q26 | ok | 100.0% | 100.0% | 66.7% | 46.0 |
| Q27 | ok | 100.0% | 100.0% | 100.0% | 40.0 |
| Q28 | ok | 100.0% | 100.0% | 100.0% | 35.8 |
| Q29 | ok | 66.7% | 100.0% | 66.7% | 61.9 |
| Q30 | ok | 100.0% | 100.0% | 100.0% | 39.6 |

Exact answers, selected evidence, full sources, and verdicts are in `answer_details.jsonl`.
The 30 questions are a small development set, not a held-out benchmark. Model checks do not establish legal correctness or completeness.

## Whole-answer review

Reviewed on December 1, 2026 by the assistant, using its own judgment rather than the MiniCheck scores. This is an AI-assisted qualitative assessment, not an independent human or legal-expert benchmark. All 30 saved answers were checked against the supplied questions, relevance labels, full relevant bill sections, and their retrieved evidence. Bills are graded as historical proposals in this collection, not as statements of current law. Answers and benchmark labels were not changed.

Rubric:

- **Correct overall:** resolves the question with an accurate main explanation and no material factual error. Short answers need not enumerate every procedural detail. Citation defects are recorded separately; this does not mean every citation is correct.
- **Partly correct:** contains a useful correct conclusion or explanation, but needs a material correction, qualification, attribution fix, or important missing coverage.
- **Incorrect / off-target:** misses the controlling provision, gives a materially wrong answer, or relies on an unrelated bill for the answer.

These are judgment categories, not a calibrated accuracy estimate. No half-credit percentage is calculated.

| Grade | Answers | Share |
|---|---:|---:|
| Correct overall | 15 | 50% |
| Partly correct | 12 | 40% |
| Incorrect / off-target | 3 | 10% |

[All 30 grades and reasons](answer_review.csv) include separate citation notes, benchmark section IDs, and a hash tying each grade to its saved answer.

- Correct overall: Q01, Q02, Q05, Q07, Q08, Q09, Q10, Q12, Q15, Q18, Q19, Q20, Q24, Q27, Q30.
- Partly correct: Q03, Q04, Q06, Q11, Q13, Q16, Q17, Q21, Q22, Q25, Q28, Q29.
- Incorrect / off-target: Q14, Q23, Q26.

The three off-target answers concern RESTRICT Act penalties (Q14), poverty-related child removal (Q23), and generative-AI disclosure requirements (Q26). Several partial answers have the correct yes/no conclusion but attach the wrong bill, explanation, or conditions. For example, Q25 names S 3312 while citing HR 7532, and Q29 explains contractor-to-agency reporting instead of the relevant agency-to-company notice. Q13 also retains its invalid citation [8].

Full-text checking qualifies the earlier excerpt-only notes: HR 2701 really does establish an agency and private rights of action; S 1409 really does impose a duty of care; HR 4552 really does contain private-entity notification requirements. Their answers still have the specific problems recorded in the CSV, but lack of support in an excerpt alone does not make their main conclusions false.

Two external cross-reference checks:

- Q10's inclusion of China is factually supported by the historical country definition in [10 USC 4872(d)(2), 2023 edition](https://www.govinfo.gov/content/pkg/USCODE-2023-title10/html/USCODE-2023-title10-subtitleA-partV-subpartI-chap385-subchapIII-sec4872.htm), even though the selected evidence omitted it.
- Q03's $250,000 figure should not have been described as wholly invented. [18 USC 3571, 2023 edition](https://www.govinfo.gov/content/pkg/USCODE-2023-title18/html/USCODE-2023-title18-partII-chap227-subchapC.htm) includes that individual-felony amount, but also permits a higher gain/loss-based fine. The answer's unqualified ceiling and unsupported citation still need correction.

The checker tests collective sentence support, not whether every citation is necessary or accurate. Its 72% sentence-support score is separate from this whole-answer review.

Q11's saved answer was rechecked after fixing sentence splitting at “Ltd.”; its generated text and sources were unchanged. Reported seconds measure the original answer run and exclude that recheck.

## Local verification

- 166 Python tests passed, including database restoration and retrieval integration checks.
- Frontend build, lint, and the comparison-data test passed.
- Five browser tests passed: citations, error handling, saved results, and two real-model questions (bank deletion rights and TikTok).
- The 30 saved records, score files, and review notes match the existing question set. No benchmark labels or search rankings were changed by the answer fixes.
