"""End-to-end checks on the real data and model (Group 2 search).

The first test always runs: a database that cannot be reached gives the RuntimeError hint. The others
need the restored database from search/README.md and the embedding model (downloaded on first use);
they are skipped when the database is not reachable.
"""

from pathlib import Path

import pytest

from search import Searcher
from search.__main__ import main as search_main
from search.corpus import load_sections

ROOT = Path(__file__).resolve().parents[1]


def test_unreachable_database_gives_hint():
    with pytest.raises(RuntimeError, match="running and restored"):
        load_sections("postgresql://nobody:nothing@127.0.0.1:1/none")


@pytest.fixture(scope="module")
def real_searcher():
    try:
        return Searcher.from_database()
    except RuntimeError as error:
        pytest.skip(f"database not reachable: {error}")


def test_real_corpus_and_answers(real_searcher):
    assert len(real_searcher.sections) == 408
    top = real_searcher.search("Would TikTok be banned in the United States?", k=4)
    assert {r.section_id.split(":")[0] for r in top} == {
        "BILLS-118hr7521ih", "BILLS-118hr7521rh", "BILLS-118hr7521rfs", "BILLS-118hr7521eh"}


def test_run_eval_reproduces_committed_rankings(real_searcher, tmp_path):
    out = tmp_path / "runs.csv"
    search_main(["run-eval", "--labels", str(ROOT / "eval" / "labels.csv"), "--out", str(out)])
    assert out.read_bytes() == (ROOT / "results" / "runs.csv").read_bytes()
