"""A sample answer stage that needs no model.

With ANSWER_BACKEND=stub the server streams this instead of asking Ollama, so the UI and its tests
run without a model. The answer is built from the real sources, says it is a sample, and has one
sentence of each verdict (supported, unsupported, uncited), so every state of the UI shows up.
"""

from __future__ import annotations

import re
import time
from collections.abc import Iterator

from answer.sources import Source

SAMPLE = "Sample answer, not written by a model."


def _heading(source: Source) -> str:
    return source.heading or "an untitled section"


def _sentences(sources: list[Source]) -> list[dict]:
    if not sources:
        return [{"text": f"{SAMPLE} Search found no sources for this question.",
                 "citations": [], "verdict": "uncited"}]

    first = sources[0]
    sentences = [{"text": f'{SAMPLE} {first.bill} has a section on "{_heading(first)}" [1].',
                  "citations": [1], "verdict": "supported"}]

    if len(sources) > 1:
        second = sources[1]
        sentences.append({"text": f'It also mentions "{_heading(second)}" in {second.bill} [2].',
                          "citations": [2], "verdict": "unsupported"})

    noun = "source" if len(sources) == 1 else "sources"
    sentences.append({"text": f"Search found {len(sources)} {noun} for this question.",
                      "citations": [], "verdict": "uncited"})
    return sentences


def answer_events(question: str, sources: list[Source], delay: float = 0.03) -> Iterator[dict]:
    sentences = _sentences(sources)
    answer = " ".join(s["text"] for s in sentences)

    for piece in re.findall(r"\S+\s*", answer):
        yield {"type": "token", "text": piece}
        time.sleep(delay)

    yield {"type": "done", "answer": answer,
           "cited": sorted({n for s in sentences for n in s["citations"]}), "invalid": []}
    yield {"type": "support", "sentences": sentences,
           "supported": sum(s["verdict"] == "supported" for s in sentences),
           "total": len(sentences)}
