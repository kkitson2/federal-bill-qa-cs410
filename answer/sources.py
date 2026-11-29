"""Numbered sources: what [n] in an answer points to.

The same section often appears in several versions of a bill, so search results are grouped by
(bill, section number) into one Source per passage. Numbering follows search rank, starting at 1.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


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
    versions: tuple[Version, ...] 

    def to_dict(self) -> dict:
        return asdict(self)
