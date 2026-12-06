"""Evaluation measures must not hide uncited claims or failed checks."""
from answer.eval import measure, write_summary


def record(answer, status="ok"):
    return {"question_id":"Q01", "question":"What?", "answer":answer, "sources":[{}],
            "sentences":[{"verdict":"supported"}], "status":status, "seconds":1.0}


def test_metrics_include_uncited_and_invalid_claims():
    m = measure(record("Supported [1]. Uncited. Invalid [9]."))
    assert m["citation_coverage"] == 2/3
    assert m["valid_citation_rate"] == 1/2
    assert m["sentence_support"] == 1/3


def test_empty_or_failed_checks_are_not_perfect_scores():
    assert measure(record(""))["citation_coverage"] is None
    assert measure(record("Claim [1].", "error"))["sentence_support"] is None


def test_summary_keeps_errors_visible(tmp_path):
    records = [record("Claim [1]."), {**record("", "error"), "question_id":"Q02", "error":"timeout"}]
    report = write_summary(records, tmp_path, {"answer_model":"test", "checker_model":"test"})
    assert report["aggregate"]["completed"] == 1
    assert report["aggregate"]["errors"] == 1
    assert "timeout" in (tmp_path / "answer_eval.csv").read_text()
