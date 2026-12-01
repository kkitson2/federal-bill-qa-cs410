"""Group 2: evaluation measures (CS410 Week 3)."""

import math

import pytest

from search.compare import (average_precision, comparison_pairs, dcg_lecture, geometric_mean, ndcg_lecture,
                            recall_at_k, reciprocal_rank, sign_test, wilcoxon)

RELS = {"r1": 2, "r2": 1, "r3": 1, "r4": 1}


def test_average_precision_divides_by_all_relevant():
    ranked = ["r1", "x", "r2", "x", "x", "r3"]  # relevant at ranks 1, 3, 6; r4 never retrieved
    assert average_precision(ranked, RELS) == pytest.approx((1 + 2 / 3 + 3 / 6) / 4)
    assert average_precision(["x"], RELS) == 0


def test_average_precision_rewards_moving_relevant_up():
    assert average_precision(["r1", "r2", "x"], RELS) > average_precision(["r1", "x", "r2"], RELS)


def test_gmap_is_dominated_by_hard_queries_unlike_map():
    easy_and_hard = [0.9, 0.9, 0.01]
    balanced = [0.6, 0.6, 0.6]
    assert sum(easy_and_hard) / 3 > sum(balanced) / 3 - 0.01
    assert geometric_mean(easy_and_hard) < geometric_mean(balanced)
    assert geometric_mean([0.0, 1.0]) == pytest.approx(math.sqrt(1e-5))


def test_reciprocal_rank_and_recall():
    assert reciprocal_rank(["x", "x", "r2"], RELS) == pytest.approx(1 / 3)
    assert reciprocal_rank(["x"], RELS) == 0
    assert recall_at_k(["r1", "x", "r2"], RELS, 2) == pytest.approx(1 / 4)


def test_significance_tests_match_scipy_reference_values():
    diffs = [0.3, -0.1, 0.2, 0.2, 0, 0.5, -0.4, 0.1, 0.25, -0.05, 0.6, 0.3]
    assert sign_test(diffs) == pytest.approx(0.2265625)  # scipy.stats.binomtest
    assert wilcoxon(diffs) == pytest.approx(0.0749356, abs=1e-6)  # scipy.stats.wilcoxon(approx, correction)
    assert sign_test([0, 0]) == wilcoxon([0, 0]) == 1.0


def test_planned_comparisons():
    assert comparison_pairs(["bm25", "tfidf", "semantic", "hybrid"]) == [
        ("tfidf", "bm25"), ("semantic", "bm25"), ("hybrid", "bm25"), ("hybrid", "semantic")]


def test_ndcg_matches_the_week3_lecture_example():
    # Week 3 slide: grades of D1..D10 are 3,2,1,1,3,1,1,2,1,1, and the collection has nine documents
    # rated 3. DCG@10 = 3 + 2/log 2 + 1/log 3 + ... + 1/log 10 and
    # IdealDCG@10 = 3 + 3/log 2 + ... + 3/log 9 + 2/log 10 (logs base 2).
    gains = [3, 2, 1, 1, 3, 1, 1, 2, 1, 1]
    dcg = 3 + sum(g / math.log2(i) for i, g in enumerate(gains[1:], start=2))
    ideal = 3 + sum(3 / math.log2(i) for i in range(2, 10)) + 2 / math.log2(10)
    assert dcg_lecture(gains, 10) == pytest.approx(dcg)
    assert dcg_lecture([3] * 9 + [2], 10) == pytest.approx(ideal)
    ranked = [f"d{i}" for i in range(1, 11)]
    rels = {sid: g for sid, g in zip(ranked, gains)} | {f"other{i}": 3 for i in range(7)}  # nine 3s in total
    assert ndcg_lecture(ranked, rels, 10) == pytest.approx(dcg / ideal)


def test_ndcg_first_rank_is_not_discounted():
    rels = {"a": 1}
    assert ndcg_lecture(["a"], rels, 10) == 1.0
    assert ndcg_lecture(["z", "a"], rels, 10) == pytest.approx(1.0)  # 1/log2(2) = 1: rank 2 not discounted either
    assert ndcg_lecture(["z", "y", "a"], rels, 10) == pytest.approx(1 / math.log2(3))
