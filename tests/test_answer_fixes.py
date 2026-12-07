"""Regressions: NOT-CHANGED markers, same-heading sections, U.S.C. citations, bad Content-Length."""

import http.client
import threading

from answer.citations import split_sentences
from answer.evidence import clean_bill_text
from answer.server import make_server
from answer.sources import group_sources
from search import SearchResult


def result(rank, package, number, heading, text, section_id=None):
    return SearchResult(
        section_id=section_id or f"{package}:{number}", bill="HR 7891", title="", number=number,
        heading=heading, citation=f"{package} section {number}", text=text, package_id=package,
        version_label=package[-2:], source_url=f"https://www.govinfo.gov/app/details/{package}",
        rank=rank, score=1 / rank, method="hybrid")


def test_not_changed_tags_are_removed_but_text_kept():
    text = "[NOT-CHANGED]\n1. Short title\n[NOT-CHANGED] This Act may be cited. [/NOT-CHANGED]\n[/NOT-CHANGED]"
    cleaned = clean_bill_text(text)
    assert "NOT-CHANGED" not in cleaned
    assert "This Act may be cited." in cleaned


def test_live_sections_with_same_heading_in_one_version_stay_separate():
    sources = group_sources([
        result(1, "BILLS-118hr7891ih", "114.", "Severability", "Title I severability."),
        result(2, "BILLS-118hr7891ih", "203.", "Severability", "Title II severability."),
    ], limit=5)
    assert [s.number for s in sources] == ["114.", "203."]
    assert [len(s.versions) for s in sources] == [1, 1]


def test_struck_and_new_text_of_one_section_still_group():
    sources = group_sources([
        result(1, "BILLS-118s1409rs", "16.", "Severability", "[ADDED] New text. [/ADDED]"),
        result(2, "BILLS-118s1409rs", "15.", "Severability", "\n[DELETED] Old text. [/DELETED]\n"),
        result(3, "BILLS-118s1409is", "15.", "Severability", "Old text."),
    ], limit=5)
    assert len(sources) == 1
    assert len(sources[0].versions) == 3


def test_other_versions_join_the_section_with_the_same_number():
    sources = group_sources([
        result(1, "BILLS-118hr7891ih", "101.", "Definitions", "Title I terms."),
        result(2, "BILLS-118hr7891ih", "201.", "Definitions", "Title II terms."),
        result(3, "BILLS-118hr7891rh", "201.", "Definitions", "Title II terms, reported."),
    ], limit=5)
    assert [[v.package_id for v in s.versions] for s in sources] == [
        ["BILLS-118hr7891ih"], ["BILLS-118hr7891ih", "BILLS-118hr7891rh"]]


def test_usc_reference_does_not_split_a_sentence():
    assert split_sentences("It amends 15 U.S.C. 45 [1]. Next point [2].") == [
        "It amends 15 U.S.C. 45 [1].", "Next point [2]."]


def test_negative_content_length_is_rejected_not_left_waiting():
    server = make_server(searcher=None, answer_stage=None, model_status=lambda m: "stub", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        connection.putrequest("POST", "/api/search")
        connection.putheader("Content-Length", "-1")
        connection.endheaders()
        response = connection.getresponse()
        assert response.status == 400
        assert b"Content-Length" in response.read()
    finally:
        server.shutdown()
        server.server_close()


def test_answer_model_runs_at_temperature_zero():
    import json

    import httpx

    from answer.llm import stream_answer

    sent = {}

    def handler(request):
        sent.update(json.loads(request.content))
        body = json.dumps({"message": {"content": "ok"}, "done": True}) + "\n"
        return httpx.Response(200, content=body.encode())

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert list(stream_answer([{"role": "user", "content": "q"}], client=client)) == ["ok"]
    assert sent["options"]["temperature"] == 0
    assert sent["options"]["presence_penalty"] > 0
    assert sent["options"]["num_predict"] > 0
