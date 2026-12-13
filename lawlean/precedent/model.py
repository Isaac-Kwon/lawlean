# SPDX-License-Identifier: Apache-2.0
"""Draft data model: court decisions and authoritative interpretations (유권해석), and which reading prevails.

A *reading* is one statement about the meaning of one concept or provision. It does not change the statute:
in Lean it is an `Interpretation` that a theorem must assume. When two readings of the same question disagree,
`prevailing` picks one by the rank of the body that issued it. Draft: see README.md for the open questions.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from enum import IntEnum


class Authority(IntEnum):
    """Smaller value prevails. Every 유권해석 kind ranks below every court kind."""

    CONSTITUTIONAL_COURT = 0     # 위헌 결정 등 (binding scope differs per decision type)
    SUPREME_EN_BANC = 1          # 대법원 전원합의체
    SUPREME = 2                  # 대법원 부
    LOWER_COURT = 3              # 하급심
    MOLEG = 4                    # 법제처 법령해석
    COMPETENT_AGENCY = 5         # 소관부처·위원회의 해석 (e.g. 개인정보보호위원회)

    @property
    def is_court(self) -> bool:
        return self <= Authority.LOWER_COURT


@dataclass(frozen=True)
class Reading:
    id: str                       # "J2024do14998.H2", "Y<agency>-<number>"
    question: str                 # what is being read, e.g. "L011357.A2.I5:final-authority"
    answer: str                   # normalised answer; two readings disagree when these differ
    authority: Authority
    issued: str                   # ISO date
    source_url: str
    case_no: str                  # 사건번호 or 안건번호
    law_version_before: str | None = None   # the text read is the one before this amendment date
    superseded_by: str | None = None        # id of a reading that expressly changed this one
    # Optional. Factors this reading says do not matter ("~여부와 관계없이", "~하더라도"), one phrase each.
    # A reading with a non-empty list is a review candidate, like every reading; empty means "not recorded".
    excluded_factors: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        """JSON form. `excluded_factors` is written only when set, so data without it stays byte-identical."""
        d = {f.name: getattr(self, f.name) for f in fields(self)}
        d["authority"] = self.authority.name
        if not self.excluded_factors:
            del d["excluded_factors"]
        else:
            d["excluded_factors"] = list(self.excluded_factors)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Reading":
        """Inverse of `to_dict`. Data written before `excluded_factors` existed loads with an empty tuple."""
        d = dict(d)
        d["authority"] = Authority[d["authority"]]
        d["excluded_factors"] = tuple(d.get("excluded_factors", ()))
        return cls(**d)


@dataclass(frozen=True)
class Resolution:
    winner: Reading | None        # None: needs a human
    outranked: tuple[Reading, ...]
    reason: str


def prevailing(readings: list[Reading]) -> Resolution:
    """Resolve readings of one question. Never decides a tie between equal ranks that disagree."""
    if len({r.question for r in readings}) > 1:
        raise ValueError("readings of different questions cannot be compared")
    live = [r for r in readings if r.superseded_by is None]
    if not live:
        return Resolution(None, (), "no reading in force")
    top = min(r.authority for r in live)
    best = sorted((r for r in live if r.authority == top), key=lambda r: r.issued, reverse=True)
    rest = tuple(r for r in live if r.authority != top)
    if len({r.answer for r in best}) > 1:
        return Resolution(None, rest, "equal rank disagrees: review candidate")
    return Resolution(best[0], rest, f"highest rank: {top.name}")
