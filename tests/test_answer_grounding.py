"""Regressions for evidence selection and citation verification; no model downloads."""
from dataclasses import replace
import json
import httpx
import numpy as np
import pytest
from answer import evidence, pipeline
from answer.citations import parse_citations
from answer.prompt import build_prompt
from answer.sources import Source
from answer.verify import check_support


def source(n=1, text="A proposed right."):
    return Source(n, "HR 1165", "7.", "Privacy", "HR 1165 section 7", text, "Reported in House", ())


@pytest.mark.parametrize("text", [
    "First claim [1]. Second claim [2].",
    "First claim. [1] Second claim. [2]",
    "First claim. [1][2] Second claim [2].",
    "First claim [1].\n\nSecond claim [2].",
    "- First claim [1]\n- Second claim [2]",
    "1. First claim [1].\n2. Second claim [2].",
    "The U.S. Congress proposes a right [1]. Another claim [2].",
])
def test_sentence_boundaries_keep_citations_with_claim(text):
    parsed = parse_citations(text, 2)
    assert len(parsed.sentences) == 2
    assert 1 in parsed.sentences[0].citations
    assert parsed.sentences[1].citations == (2,)
    assert all(s.text in text for s in parsed.sentences)


def test_relevant_evidence_beyond_old_cutoff(monkeypatch):
    text = "background " * 900 + "TikTok is named in this proposal. " * 30
    spans = evidence.passage_spans(text)
    class Model:
        def embed(self, values):
            return iter([np.array([1., 0.]) for _ in values])
    vectors = np.array([[1., 0.] if "TikTok" in text[a:b] else [0., 1.] for a,b in spans])
    monkeypatch.setattr(evidence, "_model", lambda: Model())
    monkeypatch.setattr(evidence, "_passage_vectors", lambda heading, text: (spans, vectors))
    selected = evidence.select_evidence("Would TikTok be banned?", [source(text=text)])
    assert text.index("TikTok") > 6000
    assert "TikTok" in selected[1]
    assert len(selected[1]) < len(text)
    for excerpt in selected[1].split("\n\n[...]\n\n"):
        assert excerpt in text


def test_overlapping_passages_merge_in_source_order():
    assert evidence.join_passages("abcdefghij", [(0,4),(2,6),(8,10)], [1,3,2]) == "abcdef\n\n[...]\n\nij"


def test_short_and_deleted_text_needs_no_embedding(monkeypatch):
    monkeypatch.setattr(evidence, "_model", lambda: pytest.fail("Short sources do not need embeddings"))
    assert evidence.select_evidence("right?", [source(text="New [DELETED]old[/DELETED] right")]) == {1:"New  right"}


def test_checker_keeps_later_source_and_uses_selected_evidence():
    sources = [source(text="FULL SOURCE NOT SELECTED"), source(2, "OTHER FULL SOURCE")]
    excerpts = {1:"a" * 8100, 2:"SECOND CITED EVIDENCE"}
    seen = []
    def respond(request):
        seen.append(json.loads(request.content)["prompt"])
        return httpx.Response(200, json={"response":"Yes"})
    sentences = parse_citations("A joint claim [1][2].", 2).sentences
    assert check_support(sentences, sources, httpx.Client(transport=httpx.MockTransport(respond)), evidence=excerpts) == ["supported"]
    assert "SECOND CITED EVIDENCE" in seen[0]
    assert "FULL SOURCE" not in seen[0]


def test_invalid_citation_cannot_be_marked_supported():
    sentences = parse_citations("A claim [1][9].",1).sentences
    assert check_support(sentences, [source()]) == ["unsupported"]


def test_pipeline_shares_evidence_and_marks_proposals(monkeypatch):
    sources = [source()]
    selected = {1: "The selected proposal text"}
    seen = {}
    monkeypatch.setattr(pipeline, "select_evidence", lambda q,s: selected)
    def stream(messages):
        seen["messages"] = messages
        yield "The proposal would establish a right [1]."
    def verify(sentences, sources, *, evidence):
        assert evidence is selected
        return ["supported"]
    monkeypatch.setattr(pipeline, "stream_answer", stream)
    monkeypatch.setattr(pipeline, "check_support", verify)
    events = list(pipeline.answer_events("What right?", sources))
    assert events[-1]["supported"] == 1
    assert selected[1] in seen["messages"][1]["content"]
    assert "not proof of current law" in seen["messages"][0]["content"]


def test_company_abbreviation_does_not_create_an_uncited_fragment():
    text = 'The proposal names ByteDance, Ltd. or TikTok [1]. The exemption applies [1].'
    parsed = parse_citations(text, 1)
    assert len(parsed.sentences) == 2
    assert all(s.citations == (1,) for s in parsed.sentences)
