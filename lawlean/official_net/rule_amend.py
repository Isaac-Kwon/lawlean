# SPDX-License-Identifier: Apache-2.0
"""What the latest amendment of each administrative rule changed (LAWGO_ANALYSES B10): B6 for rules.

admrulOldAndNew answers have the same shape as oldAndNew; the classifier of amend_content.py is shared. The data is
partial: the collection holds only part of the listed amendments (answers that said "no comparison" were once dropped),
so the run reports its coverage against admrulOldAndNewList and does not claim completeness.
"""
from __future__ import annotations

from pathlib import Path

from .amend_content import amendment_content
from .common import Board, Cache

CFG = {"stage": "official_rule_amendments", "title": "What the latest amendment of each rule changed",
       "title_ko": "행정규칙의 최근 개정이 바꾼 내용", "target": "admrulOldAndNew", "list_target": "admrulOldAndNewList",
       "list_serial": "신구법일련번호", "id_key": "행정규칙ID", "serial_key": "행정규칙일련번호", "name_key": "행정규칙명",
       "date_key": "발령일자", "prefix": "R", "partial": True}


def rule_amendments(a, cache: Cache, board: Board, dest: Path) -> None:
    amendment_content(a, cache, board, dest, CFG)
