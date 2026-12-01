"""Split an answer into sentences and extract [n] source citations."""

from __future__ import annotations

import re
from dataclasses import dataclass

CITATION_RE = re.compile(r"\[(\d+)\]")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


@dataclass(frozen=True)
class Sentence:
    text: str
    citations: tuple[int, ...]


@dataclass(frozen=True)
class Parsed:
    sentences: tuple[Sentence, ...]
    cited: tuple[int, ...]
    invalid: tuple[int, ...]


def parse_citations(answer: str, n_sources: int) -> Parsed:
    raw_sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(answer.strip()) if s.strip()]
    sentences: list[Sentence] = []
    valid_seen: list[int] = []
    invalid_seen: list[int] = []

    for text in raw_sentences:
        nums: list[int] = []
        for match in CITATION_RE.finditer(text):
            num = int(match.group(1))
            if num not in nums:
                nums.append(num)
            if 1 <= num <= n_sources:
                if num not in valid_seen:
                    valid_seen.append(num)
            else:
                if num not in invalid_seen:
                    invalid_seen.append(num)
        sentences.append(Sentence(text=text, citations=tuple(nums)))

    return Parsed(
        sentences=tuple(sentences),
        cited=tuple(valid_seen),
        invalid=tuple(invalid_seen),
    )
