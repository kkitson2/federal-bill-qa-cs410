"""Split an answer into sentences and extract [n] source citations."""

from __future__ import annotations

import re
from dataclasses import dataclass

CITATION_RE = re.compile(r"\[(\d+)\]")
SENTENCE_END_RE = re.compile(r"[.!?][\"”')]*(?:[ \t]*\[\d+\])*(?=\s|$)")
ABBREVIATION_RE = re.compile(r"(?:\b(?:U\.S\.C|U\.S|H\.R|S|Sec|No|Mr|Mrs|Dr|Ltd|Inc|Corp|e\.g|i\.e))\.$", re.IGNORECASE)


def split_sentences(answer: str) -> list[str]:
    ends = {len(answer)}
    for match in SENTENCE_END_RE.finditer(answer):
        prefix = answer[:match.start() + 1]
        line = prefix.rsplit("\n", 1)[-1].strip()
        if ABBREVIATION_RE.search(prefix) or re.fullmatch(r"\d+\.", line):
            continue
        ends.add(match.end())
    # Paragraphs and list items can have no terminal punctuation.
    for match in re.finditer(r"\n[ \t]*\n+|\n(?=[ \t]*(?:[-*•]|\d+[.)])\s)", answer):
        ends.add(match.start())
    pieces = []
    start = 0
    for end in sorted(ends):
        piece = answer[start:end].strip()
        if piece:
            pieces.append(piece)
        start = end
    return pieces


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
    raw_sentences = split_sentences(answer)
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
