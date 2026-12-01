"""Check whether each cited sentence is supported by its cited sources."""

from __future__ import annotations

import re
from collections.abc import Sequence

import httpx

from answer import llm
from answer.citations import Sentence
from answer.prompt import clean_bill_text
from answer.sources import Source

Verdict = str  # "supported" | "unsupported" | "uncited"


def _strip_citations(text: str) -> str:
    cleaned = re.sub(r"\s*\[\d+\]", "", text).strip()
    return cleaned or text


def _build_check_prompt(claim: str, passage: str) -> str:
    return (
        "Determine whether the claim is factually supported by the document.\n"
        f"Document: {passage}\n"
        f"Claim: {claim}\n"
        "Answer Yes or No:"
    )


def check_support(
    sentences: Sequence[Sentence],
    sources: Sequence[Source],
    client: httpx.Client | None = None,
    *, evidence: dict[int, str] | None = None,
) -> list[Verdict]:
    by_num = {s.n: s for s in sources}
    model = llm.check_model()
    verdicts: list[Verdict] = []

    for sent in sentences:
        valid_nums = [n for n in sent.citations if n in by_num]
        if any(n not in by_num for n in sent.citations):
            verdicts.append("unsupported")
            continue
        if not valid_nums:
            verdicts.append("uncited" if not sent.citations else "unsupported")
            continue

        passages = []
        for n in valid_nums:
            src = by_num[n]
            sec = f" §{src.number.rstrip('.')}" if src.number else ""
            text = evidence[n] if evidence is not None else clean_bill_text(src.text)
            passages.append(f"{src.bill}{sec}, {src.text_version}: {text}")

        combined = "\n\n".join(passages)
        claim = _strip_citations(sent.text)
        reply = llm.generate(_build_check_prompt(claim, combined), model=model, client=client)
        verdicts.append("supported" if reply.strip().lower().startswith("yes") else "unsupported")

    return verdicts
