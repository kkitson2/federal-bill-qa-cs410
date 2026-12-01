"""Build chat messages for the answer model from grouped bill sources."""

from __future__ import annotations

import re

from answer.sources import Source

MAX_SOURCE_CHARS = 6000


def clean_bill_text(text: str) -> str:
    """Strip nested [DELETED]...[/DELETED] spans and unwrap [ADDED]/[TABLE] tags."""
    out: list[str] = []
    depth = 0
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("[DELETED]", i):
            depth += 1
            i += len("[DELETED]")
        elif text.startswith("[/DELETED]", i):
            if depth > 0:
                depth -= 1
            i += len("[/DELETED]")
        else:
            if depth == 0:
                out.append(text[i])
            i += 1

    cleaned = "".join(out)
    cleaned = re.sub(r"\[/?(?:ADDED|TABLE)\]", "", cleaned)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def format_source(source: Source, max_chars: int = MAX_SOURCE_CHARS) -> str:
    sec = f" §{source.number.rstrip('.')}" if source.number else ""
    header = f"[{source.n}] {source.bill}{sec}, {source.text_version}"
    if source.heading:
        header += f" — {source.heading}"

    body = clean_bill_text(source.text)
    if len(body) > max_chars:
        body = body[:max_chars].rstrip() + "..."
    return f"{header}\n{body}"


def build_prompt(question: str, sources: list[Source]) -> list[dict]:
    context = "\n\n---\n\n".join(format_source(s) for s in sources)
    system = (
        "You answer questions about U.S. federal bills using only the numbered sources provided. "
        "Cite every factual statement with bracketed source numbers like [1] or [1][2] at the end "
        "of each sentence. Do not invent facts or cite numbers outside the provided sources. "
        "If the sources do not answer the question, state that clearly."
    )
    user = f"Sources:\n\n{context}\n\nQuestion: {question}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
