"""Select relevant excerpts without changing search rankings or the full source text."""

from __future__ import annotations

import re
from functools import lru_cache

from answer.sources import Source
from search.semantic import DEFAULT_MODEL, QUERY_PREFIX, cache_dir, check_pinned_model

SHORT_SOURCE_CHARS = 6000
CHUNK_WORDS = 200
CHUNK_OVERLAP = 50
PASSAGES_PER_SOURCE = 3


def clean_bill_text(text: str) -> str:
    """Strip nested [DELETED]...[/DELETED] spans and unwrap [ADDED]/[NOT-CHANGED]/[TABLE] tags."""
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
    cleaned = re.sub(r"\[/?(?:ADDED|NOT-CHANGED|TABLE)\]", "", cleaned)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def passage_spans(text: str) -> list[tuple[int, int]]:
    words = list(re.finditer(r"\S+", text))
    return [(words[i].start(), words[min(i + CHUNK_WORDS, len(words)) - 1].end())
            for i in range(0, max(len(words) - CHUNK_OVERLAP, 1), CHUNK_WORDS - CHUNK_OVERLAP)] if words else []


def join_passages(text: str, spans: list[tuple[int, int]], scores) -> str:
    chosen = sorted(sorted(range(len(spans)), key=lambda i: (-float(scores[i]), i))[:PASSAGES_PER_SOURCE])
    merged: list[tuple[int, int]] = []
    for i in chosen:
        start, end = spans[i]
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return "\n\n[...]\n\n".join(text[start:end] for start, end in merged)


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    model = TextEmbedding(model_name=DEFAULT_MODEL, cache_dir=str(cache_dir() / "models"))
    check_pinned_model(cache_dir() / "models")
    return model


@lru_cache(maxsize=64)
def _passage_vectors(heading: str, text: str):
    import numpy as np
    spans = passage_spans(text)
    passages = [f"{heading}\n{text[a:b]}" for a, b in spans]
    vectors = np.asarray(list(_model().embed(passages)), dtype=np.float32)
    vectors /= np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
    return spans, vectors


def select_evidence(question: str, sources: list[Source]) -> dict[int, str]:
    cleaned = {s.n: clean_bill_text(s.text) for s in sources}
    long_sources = [s for s in sources if len(cleaned[s.n]) > SHORT_SOURCE_CHARS]
    if not long_sources:
        return cleaned
    import numpy as np
    q = np.asarray(next(iter(_model().embed([QUERY_PREFIX + question]))), dtype=np.float32)
    q /= max(float(np.linalg.norm(q)), 1e-12)
    for source in long_sources:
        text = cleaned[source.n]
        spans, vectors = _passage_vectors(source.heading, text)
        cleaned[source.n] = join_passages(text, spans, vectors @ q)
    return cleaned
