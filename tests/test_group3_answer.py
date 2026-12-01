"""End-to-end integration tests for Group 3 prompt, citations, verification, and pipeline."""

from __future__ import annotations

import json

import httpx

from answer import pipeline
from answer.citations import parse_citations
from answer.prompt import build_prompt, clean_bill_text
from answer.sources import Source, group_sources
from answer.verify import check_support
from search import SearchResult


def _sample_sources() -> list[Source]:
    r1 = SearchResult(
        section_id="BILLS-118hr1165ih:sec8",
        bill="HR 1165",
        title="Data Privacy Act of 2023",
        number="8.",
        heading="Access and deletion rights",
        citation="118th Congress, HR 1165, ih, section 8.",
        text="A consumer may [DELETED]never [DELETED]or rarely [/DELETED][/DELETED]request deletion of nonpublic personal information [1].",
        package_id="BILLS-118hr1165ih",
        version_label="Introduced in House",
        source_url="https://www.govinfo.gov/app/details/BILLS-118hr1165ih",
        rank=1,
        score=0.05,
        method="hybrid",
    )
    return group_sources([r1], limit=5)


def test_clean_nested_deleted():
    raw = "Keep this [DELETED]outer [DELETED]inner[/DELETED] text[/DELETED] end."
    assert clean_bill_text(raw) == "Keep this  end."


def test_parse_citations():
    parsed = parse_citations(
        "Consumers can request data deletion [1]. Out of range [9]. No cite here.",
        n_sources=1,
    )
    assert len(parsed.sentences) == 3
    assert parsed.cited == (1,)
    assert parsed.invalid == (9,)
    assert parsed.sentences[0].citations == (1,)
    assert parsed.sentences[2].citations == ()


def test_check_support_and_pipeline(monkeypatch):
    sources = _sample_sources()
    messages = build_prompt("Can a consumer request deletion?", sources)
    assert len(messages) == 2
    assert "HR 1165 §8" in messages[1]["content"]
    assert "[DELETED]" not in messages[1]["content"]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/chat":
            lines = [
                json.dumps({"message": {"content": "Yes, a consumer may request deletion [1]. "}}),
                json.dumps({"message": {"content": "Uncited claim."}}),
            ]
            return httpx.Response(200, text="\n".join(lines) + "\n")
        if request.url.path == "/api/generate":
            return httpx.Response(200, json={"response": "Yes"})
        return httpx.Response(404)

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr("answer.llm._client", mock_client)

    parsed = parse_citations("Yes, a consumer may request deletion [1]. Uncited claim.", len(sources))
    verdicts = check_support(parsed.sentences, sources, client=mock_client)
    assert verdicts == ["supported", "uncited"]

    events = list(pipeline.answer_events("Can a consumer request deletion?", sources))
    types = [e["type"] for e in events]
    assert types == ["token", "token", "done", "support"]
    support = events[-1]
    assert support["supported"] == 1
    assert support["total"] == 2
