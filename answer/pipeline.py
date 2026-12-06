"""The real answer stage ANSWER_BACKEND=ollama serves this; stub.py is the same stage with no model. 
"""

from __future__ import annotations

from collections.abc import Iterator

from answer.citations import parse_citations
from answer.llm import LLMError, stream_answer
from answer.prompt import build_prompt
from answer.evidence import select_evidence
from answer.sources import Source
from answer.verify import check_support


def answer_events(question: str, sources: list[Source], *,
                  evidence: dict[int, str] | None = None) -> Iterator[dict]:
    if not sources:
        yield {"type": "done", "answer": "", "cited": [], "invalid": []}
        yield {"type": "support", "sentences": [], "supported": 0, "total": 0}
        return

    evidence = select_evidence(question, sources) if evidence is None else evidence
    messages = build_prompt(question, sources, evidence)
    pieces: list[str] = []
    try:
        for text in stream_answer(messages):
            pieces.append(text)
            yield {"type": "token", "text": text}
    except LLMError as error:
        yield {"type": "error", "stage": "llm", "message": str(error)}
        return

    answer = "".join(pieces)
    parsed = parse_citations(answer, len(sources))
    yield {"type": "done", "answer": answer,
           "cited": list(parsed.cited), "invalid": list(parsed.invalid)}

    try:
        verdicts = check_support(parsed.sentences, sources, evidence=evidence)
    except LLMError as error:
        yield {"type": "error", "stage": "checker", "message": str(error)}
        return

    if len(verdicts) != len(parsed.sentences):
        raise ValueError(f"check_support gave {len(verdicts)} verdicts "
                         f"for {len(parsed.sentences)} sentences")

    sentences = [{"text": s.text, "citations": list(s.citations), "verdict": verdict}
                 for s, verdict in zip(parsed.sentences, verdicts)]
    yield {"type": "support", "sentences": sentences,
           "supported": sum(s["verdict"] == "supported" for s in sentences),
           "total": len(sentences)}