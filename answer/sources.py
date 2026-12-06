"""Numbered sources: what [n] in an answer points to.

The same section often appears in several versions of a bill, so search results are grouped into one
Source per passage, keyed by bill and heading (section numbers change between versions; a record
with no heading is its own group). Numbering follows search rank, starting at 1.

A Source takes its text from the latest version of the bill that contains the passage and is not
entirely struck ([DELETED]...[/DELETED]), so answers describe the bill as it stands rather than an
earlier draft. Versions are ordered by legislative stage, read from the package_id suffix.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from search import DEFAULT_METHOD, Searcher, SearchResult
from search.engine import MAX_K

STAGES = {"ih": 0, "is": 0, "rh": 1, "rs": 1, "eh": 2, "es": 2,
          "rfs": 3, "rfh": 3, "eah": 4, "eas": 4, "enr": 5}


@dataclass(frozen=True)
class Version:
    section_id: str  # matches eval/labels.csv
    package_id: str  # e.g. BILLS-118hr1165ih
    version_label: str  # e.g. Introduced in House
    source_url: str  # GovInfo page for this version
    rank: int  # position in the search results
    score: float


@dataclass(frozen=True)
class Source:
    n: int
    bill: str
    number: str
    heading: str
    citation: str
    text: str
    text_version: str
    versions: tuple[Version, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _key(result: SearchResult) -> tuple[str, str]:
    heading = " ".join(result.heading.split()).casefold()
    return (result.bill, heading or result.section_id)


def _is_struck(text: str) -> bool:
    text = text.strip()
    return text.startswith("[DELETED]") and text.endswith("[/DELETED]")


def _stage(package_id: str) -> int:
    match = re.search(r"[a-z]+$", package_id)
    return STAGES.get(match.group(), -1) if match else -1


def _source(n: int, group: list[SearchResult]) -> Source:
    candidates = [r for r in group if not _is_struck(r.text)] or group
    chosen = max(candidates, key=lambda r: _stage(r.package_id))
    return Source(
        n=n,
        bill=chosen.bill,
        number=chosen.number,
        heading=chosen.heading,
        citation=chosen.citation,
        text=chosen.text,
        text_version=chosen.version_label,
        versions=tuple(
            Version(section_id=r.section_id, package_id=r.package_id,
                    version_label=r.version_label, source_url=r.source_url,
                    rank=r.rank, score=r.score)
            for r in group
        ),
    )


def group_sources(results: list[SearchResult], limit: int) -> list[Source]:
    groups: dict[tuple[str, str], list[SearchResult]] = {}
    for result in results:
        groups.setdefault(_key(result), []).append(result)
    return [_source(n, group) for n, group in enumerate(list(groups.values())[:limit], start=1)]


def find_sources(searcher: Searcher, question: str, k: int, method: str = DEFAULT_METHOD) -> list[Source]:
    if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= MAX_K:
        raise ValueError(f"k must be an integer from 1 to {MAX_K}")
    results = searcher.search(question, k=min(3 * k, MAX_K), method=method)
    return group_sources(results, k)
