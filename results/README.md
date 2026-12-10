# Search method comparison

Eight retrieval methods on the 30 labeled questions in `eval/labels.csv`, top 10 sections each,
judged with the CS410 Week 3 methodology (Cranfield-style test collection, ranked-list measures,
paired significance tests). nDCG uses the lecture's DCG: the first result is not discounted and the
result at rank i >= 2 is divided by log2(i). Precision comes from `eval/score.py`, whose
nDCG divides rank i by log2(i+1); that version is kept as an extra column in comparison.md.

Files: [runs.csv](runs.csv) (all rankings), [comparison.md](comparison.md) (all measures, all
planned tests, per-question nDCG@10). Re-run: [search/README.md](../search/README.md#re-running-the-evaluation).

## Headline (nDCG@10)

| **0.515** | **0.637** | **0.603** |
|:---:|:---:|:---:|
| BM25 | Semantic | Hybrid |
| Keyword baseline | Highest score | Default method |

Semantic retrieval scored highest on these plain-language questions, ahead of every keyword
model on every measure. Hybrid fuses semantic with BM25 so that exact legal wording (defined
terms such as "data broker") can still match; these questions rarely test that, so this benefit
is expected rather than measured. Bill numbers are not in the keyword index, so they cannot be
searched. Hybrid remains the chosen default, although semantic scored higher on every measure.
No nDCG@10 difference between methods is significant at 0.05 under either unadjusted test
(hybrid vs BM25: sign test p=0.077, Wilcoxon p=0.083). On AP, hybrid and semantic beat BM25 under
the sign test only. These are 30 questions, so the evidence is weak in both directions. Details below.

## Setup

- **Corpus**: 408 records of `intermediate.sections` (20 bills, 39 versions): 396 sections and 12
  `document_context` records (tables of contents, amendment instructions, 3 empty placeholders),
  snapshot `ec140f4e...` from `database/manifest.json`.
- **Keyword index**: the heading is added twice in front of the section text (a simple heading
  boost; unlike true BM25F it also lengthens the document and has no per-field length
  normalization). Every section text already starts with its number and heading, so a heading
  appears three times in total. The weight of 2 is our own choice, not a lecture default, and was
  not tuned. Then lowercase words, stopwords removed, Porter stemmer (agrees with NLTK's
  original-algorithm Porter on every corpus word longer than two letters).
- **Embeddings**: `BAAI/bge-small-en-v1.5` via fastembed (ONNX file
  `Qdrant/bge-small-en-v1.5-onnx-Q@aa8f8b06`, sha256 `51f1bd0a...f2431`); 200-word chunks with
  50-word overlap, heading prefixed, section = best chunk.
- **Parameters**: standard lecture/literature defaults. The 30 questions are our only test set,
  so no parameter was tuned on them. Two changes came after early results were visible: the
  ad-hoc suffix stripper of the first version was replaced by the standard Porter stemmer (the
  lectures recommend stemming but do not name an algorithm), and BM25's IDF changed from the
  Lucene form log(1 + (M - df + 0.5)/(df + 0.5)) to the lecture form log((M+1)/df). Rescored with
  the lecture nDCG, the early runs (commit 6f01175) give BM25 nDCG@10 0.567; the final run gives
  0.515. The drop comes from both changes together, not from stemming alone (finding 6 compares
  stemming on and off with the final IDF). In 6f01175, hybrid vs BM25 had sign test p=0.118 and
  Wilcoxon p=0.182, and semantic vs BM25 0.167 and 0.409.
- **Other choices checked against the test questions or fixed later**:
  - In the first version the bill title was left out of the keyword index after a quick check
    on these questions. With the final code and the lecture nDCG, BM25 scores 0.534 with the title
    and 0.515 without. The title stays out, because putting it back now would be choosing by
    the test set.
  - On 29 Nov a code audit found that `bm25_prf` gave the original query terms an extra idf
    factor, so it did not match "BM25 plus feedback". It now maps the Rocchio update back to BM25
    query counts, and with beta=0 it ranks exactly like `bm25` (tested). Before the fix it scored
    nDCG@10 0.413 (worse than BM25 on 11 questions, sign test p=0.006, Wilcoxon p=0.004); after
    the fix 0.463, with no difference detected. Only `bm25_prf` changed.
  - On 30 Nov a second audit found that `eval/score.py` uses a different nDCG discount from the
    lecture. The search comparison now computes nDCG the lecture's way; the rankings did not change.
    With the old discount, hybrid vs BM25 had been significant under both tests (0.019 / 0.042).
- **Determinism**: two full runs, one from an empty cache with a fresh model download, produced
  byte-identical `runs.csv`.

| Method | Model (CS410 week) |
| --- | --- |
| tfidf | Pivoted length normalization VSM, b=0.2 (Week 2) |
| bm25 | BM25, k1=1.2, b=0.75, lecture IDF log((M+1)/df) (Week 2) |
| bm25plus | BM25+, delta=1 (Week 2) |
| ql_jm | Query likelihood, Jelinek-Mercer, lambda=0.1 (Week 4) |
| ql_dirichlet | Query likelihood, Dirichlet prior, mu=2000 (Week 4) |
| bm25_prf | BM25 with Rocchio-style pseudo-relevance feedback (our adaptation of the Week 5 idea, which the lecture shows for the vector space model), top 5, alpha=1, beta=0.5, gamma=0, +10 terms |
| semantic | Dense embeddings, cosine similarity |
| hybrid | Reciprocal rank fusion (k=60) of bm25 + semantic, equal weights (the default) |

## Results

| Method | P@3 | P@5 | P@10 | R@10 | MAP | gMAP | MRR | nDCG@3 | nDCG@5 | nDCG@10 |
|---|---|---|---|---|---|---|---|---|---|---|
| tfidf | 0.233 | 0.213 | 0.163 | 0.602 | 0.405 | 0.017 | 0.442 | 0.351 | 0.403 | 0.465 |
| bm25 | 0.244 | 0.240 | 0.173 | 0.616 | 0.421 | 0.025 | 0.479 | 0.403 | 0.468 | 0.515 |
| bm25plus | 0.244 | 0.220 | 0.160 | 0.569 | 0.375 | 0.016 | 0.429 | 0.366 | 0.406 | 0.453 |
| ql_jm | 0.278 | 0.240 | 0.180 | 0.657 | 0.476 | 0.050 | 0.548 | 0.467 | 0.494 | 0.554 |
| ql_dirichlet | 0.233 | 0.227 | 0.180 | 0.632 | 0.393 | 0.039 | 0.445 | 0.350 | 0.392 | 0.471 |
| bm25_prf | 0.222 | 0.240 | 0.173 | 0.616 | 0.398 | 0.022 | 0.443 | 0.316 | 0.412 | 0.463 |
| **semantic** | **0.367** | **0.280** | **0.203** | **0.737** | **0.547** | **0.113** | **0.683** | **0.566** | **0.568** | **0.637** |
| **hybrid** | 0.322 | 0.260 | 0.180 | 0.680 | 0.527 | 0.077 | 0.655 | 0.541 | 0.551 | 0.603 |

MAP and gMAP use the top 10 only (AP divides by all relevant sections, so unretrieved ones count
as 0); gMAP floors AP at 1e-5. P@10 is low partly by construction: many questions have fewer than
10 relevant sections and `score.py` divides by k.

Planned paired tests on per-question nDCG@10 (two-sided; AP results are in comparison.md):

| A vs B | mean diff | A better / B better / tie | sign test p | Wilcoxon p |
|---|---|---|---|---|
| tfidf vs bm25 | -0.050 | 2 / 9 / 19 | 0.065 | 0.120 |
| bm25plus vs bm25 | -0.062 | 2 / 9 / 19 | 0.065 | 0.109 |
| ql_jm vs bm25 | +0.039 | 6 / 5 / 19 | 1.000 | 0.230 |
| ql_dirichlet vs bm25 | -0.044 | 5 / 8 / 17 | 0.581 | 0.485 |
| bm25_prf vs bm25 | -0.052 | 2 / 8 / 20 | 0.109 | 0.103 |
| semantic vs bm25 | +0.122 | 13 / 5 / 12 | 0.096 | 0.117 |
| hybrid vs bm25 | +0.088 | 12 / 4 / 14 | 0.077 | 0.083 |
| hybrid vs semantic | -0.034 | 5 / 8 / 17 | 0.581 | 0.442 |

All p-values are unadjusted. In total 32 were computed (8 comparisons, 2 measures, 2 tests), and
testing that many increases the chance of false positives, so treat the significance results as
exploratory. The sign test is exact; the Wilcoxon signed-rank test uses the normal approximation
with tie and continuity corrections. Agreement between the two tests does not correct for multiple
comparisons. With a Bonferroni correction over all 32 (cutoff 0.05/32, about 0.0016), none of them
is significant.

## Findings

1. **No test detected a difference from BM25 for any other method on nDCG@10.** TF-IDF with
   pivoted normalization, BM25+, both query-likelihood variants, feedback, semantic and hybrid all
   have p>0.05 against BM25. This small test set does not establish equivalent performance. The
   classic models share TF transformation and document-length normalization; query likelihood with
   smoothing is the same story from the probabilistic side (its rank-equivalent form is itself a
   TF-IDF-and-length-normalization function; the tests check on a small example that, for the
   documents that share a query term, it differs from the full log p(q|d) only by a constant).
2. **Semantic search scored highest.** Questions are in everyday language while bills use legal
   wording. Semantic search scores higher than BM25 on every measure (nDCG@10 +0.122, MRR 0.68 vs
   0.48, gMAP 4 times higher: fewer complete failures), better on 13 questions and worse on 5, but
   the nDCG@10 difference is not significant (sign test p=0.096, Wilcoxon p=0.117). On AP the sign
   test gives p=0.041. Q11 ("Would TikTok be banned?") shows two effects for BM25. Its first hit is a
   short section (117 tokens) that says "TikTok" 3 times, which beats the long relevant section
   (901 tokens) that says it once: term frequency with length normalization. Its second hit never
   mentions TikTok and matches only "ban", while the relevant bill says "prohibit": a wording gap.
   BM25 still finds all four relevant versions at ranks 3 to 6.
3. **We kept hybrid as the default, although semantic scored higher.** Hybrid scores above BM25
   (nDCG@10 +0.088, better on 12 questions, worse on 4; sign test p=0.077, Wilcoxon p=0.083; on AP
   sign test p=0.019, Wilcoxon p=0.061). Semantic scored higher than hybrid on every measure, and
   neither test detected a difference between them (p between 0.44 and 0.61), which does not prove the
   methods are equivalent. Hybrid was the plan before any evaluation existed: the repository's first
   commit (c1b0e75, before the test questions and labels were added) already describes the system as
   "BM25 + semantic search + RRF". We did not switch the default after seeing these results: picking
   the method with the best score on our only test set would be tuning on it, and a fair choice needs
   separate questions. The reason to keep BM25 in the fusion is exact matching of legal wording
   (defined terms) that real users may type. These plain-language questions rarely test it, so that
   benefit is not measured here. Bill numbers are not indexed at all (BM25 returns nothing for
   "HR 7521"). BM25 beats hybrid on 4 questions (Q02, Q12, Q13, Q24), so fusion does not always keep
   a keyword win; on Q12, where BM25 scores 0.498, semantic and hybrid both score 0. Equal-weight
   fusion also costs several questions where semantic is strong (Q26 from 0.776 to 0.097, Q21 from
   0.595 to 0.101, Q28 from 1.000 to 0.409). We did not tune the weight on the test questions.
   Fusing the stronger keyword model (ql_jm) was not tested.
4. **Pseudo-relevance feedback did not help** (nDCG@10 0.463 vs 0.515 for BM25; worse on 8
   questions, better on 2; sign test p=0.109, Wilcoxon p=0.103, so no difference was detected).
   Week 5 warns that pseudo feedback assumes the top documents are relevant. In 8 of 30 questions
   the five feedback sections cover at most two distinct headings (the same section in several
   bill versions); we did not find a clear link between that and the losses.
5. **BM25+ did not help.** Its lower bound favors long sections that mention query words in
   passing; the corpus mixes 1-line sections with 77k-character ones.
6. **Stemming is not decisive.** Without stemming, BM25 scores 0.540 and QL-JM 0.512; with Porter,
   0.515 and 0.554. The effect flips sign between models, so we keep the standard Porter stemmer.
7. **Shared failures are vocabulary gaps.** Q06 ("Could I sue a company myself...") needs
   "Private rights of action" / "Enforcement by persons"; Q16 ("What harms ... protect kids
   from?") needs "Duty of care". Every method scores 0 on both (BM25 and semantic first reach a
   relevant section at rank 19 to 44), and Q04 and Q29 fail for 7 of 8 methods. Legal terms of art
   are where a small general-purpose embedding model also falls short.

## Limits

- 30 questions is a small test set; both performance estimates and significance results are uncertain.
- Default parameters only; tuning (e.g. BM25 b, fusion weight, mu) would need separate tuning
  questions to avoid overfitting.
- Labels cover every kept copy of a section across bill versions (struck-out [DELETED] copies are
  excluded), so listing several versions of the same section is rewarded here; the app may still
  want to group them.
- The search can return the 47 struck-out [DELETED] sections and the 12 `document_context` records
  (one of them also struck out, 3 empty). Each result has `record_type` and `struck_out` fields so
  the app can hide or label them; ranking does not use them.
- Semantic search scores a section by its best chunk, so long sections, with more chunks, get
  more chances at a high score: a length bias that keyword models normalize for.
- `semantic` and `hybrid` always return k results, even for a nonsense or non-English question;
  there is no "no good answer" signal. Questions longer than the model's 512-token limit are cut off.
- lambda=0.1 for Jelinek-Mercer is a common default for short keyword queries; these questions are
  full sentences, where a larger lambda often works better. It was not tuned.
- The corpus only records each bill's own latest action. The text of HR 7521 and HR 7520 was
  enacted as Divisions H and I of Public Law 118-50 (April 2024), so "not law" cannot be read off
  this data.

## Whole-answer review

Reviewed on December 9, 2026 by the assistant, using its own judgment rather than the
MiniCheck scores. This is an AI-assisted qualitative assessment, not an independent human or
legal-expert benchmark. All 30 saved answers were checked against the supplied questions,
relevance labels, full relevant bill sections, and their retrieved evidence. Bills are graded
as historical proposals in this collection, not as statements of current law. Answers and
benchmark labels were not changed.

Rubric:

- **Correct overall:** resolves the question with an accurate main explanation and no
  material factual error. Short answers need not enumerate every procedural detail. Citation
  defects are recorded separately; this does not mean every citation is correct.
- **Partly correct:** contains a useful correct conclusion or explanation, but needs a
  material correction, qualification, attribution fix, or important missing coverage.
- **Incorrect / off-target:** misses the controlling provision, gives a materially wrong
  answer, or relies on an unrelated bill for the answer.

These are judgment categories, not a calibrated accuracy estimate. No half-credit percentage
is calculated.

| Grade | Answers | Share |
|---|---:|---:|
| Correct overall | 16 | 53.3% |
| Partly correct | 10 | 33.3% |
| Incorrect / off-target | 4 | 13.3% |

[All 30 grades and reasons](answer_review.csv) include separate citation notes, benchmark
section IDs, and a hash tying each grade to its saved answer.

- Correct overall: Q01, Q02, Q05, Q07, Q08, Q09, Q10, Q12, Q15, Q18, Q19, Q20, Q21, Q24, Q27, Q30.
- Partly correct: Q03, Q04, Q06, Q11, Q13, Q16, Q17, Q22, Q25, Q28.
- Incorrect / off-target: Q14, Q23, Q26, Q29.

The four off-target answers concern RESTRICT Act penalties (Q14), poverty-related child
removal (Q23), generative-AI disclosure requirements (Q26), and agency-to-company breach
notification (Q29). Several partial answers have the correct yes/no conclusion but attach the
wrong bill, explanation, or conditions. For example, Q25 cites HR 7532 and describes public
governance disclosures, but incorrectly concludes that individual notification is not explicitly
required. Q13 also retains its invalid citation [8].

Full-text checking qualifies the earlier excerpt-only notes: HR 2701 really does establish an
agency and private rights of action; S 1409 really does impose a duty of care; HR 4552 really
does contain private-entity notification requirements. Their answers still have the specific
problems recorded in the CSV. In particular, Q29 now concludes that agencies would not have
to notify companies, which contradicts the relevant provision.

Two external cross-reference checks:

- Q10's inclusion of China is factually supported by the historical country definition in [10
  USC 4872(d)(2), 2023 edition](https://www.govinfo.gov/content/pkg/USCODE-2023-title10/html/USCODE-2023-title10-subtitleA-partV-subpartI-chap385-subchapIII-sec4872.htm), even though the
  selected evidence omitted it.
- Q03's $250,000 figure should not have been described as wholly invented. [18 USC 3571, 2023
  edition](https://www.govinfo.gov/content/pkg/USCODE-2023-title18/html/USCODE-2023-title18-partII-chap227-subchapC.htm) includes that individual-felony amount, but
  also permits a higher gain/loss-based fine. The answer's unqualified ceiling and unsupported
  citation still need correction.

The checker tests collective sentence support, not whether every citation is necessary or
accurate. Its 76.3% sentence-support score is separate from this whole-answer review.
