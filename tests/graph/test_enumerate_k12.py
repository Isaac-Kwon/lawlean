# SPDX-License-Identifier: Apache-2.0
"""Stage 01: amending acts' quoted wording and subordinate statutes whose titles 01 used not to link."""
import importlib.util
from pathlib import Path

from lawlean.corpus.parse import parse_text

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("enumerate01", ROOT / "scripts" / "01_enumerate.py")
enumerate01 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(enumerate01)

AMENDING = """---
제목: 갑규칙 등 일부개정을 위한 규칙
법령ID: '000009'
---
# 갑규칙 등 일부개정을 위한 규칙

##### 제1조 (「갑규칙」의 개정)

갑규칙 일부를 다음과 같이 개정한다. 제3조를 다음과 같이 한다. 제3조(위임) 법 제4조에 따른 사항은

**②** 수수료는 대통령령으로 정한다.

##### 제2조 (시행)

이 규칙은 공포한 날부터 시행한다.
"""


def test_amending_article_is_marked_with_its_units():
    arts = parse_text(AMENDING)["articles"]
    assert arts[0]["amends"] == "갑규칙" and arts[0]["amendment_text"]
    assert all(c["amendment_text"] for c in arts[0]["children"])
    assert "amends" not in arts[1] and "amendment_text" not in arts[1]


def test_bare_amending_instruction():
    doc = parse_text("# 우편법\n\n##### 제0조\n\n제18조제1항을 다음과 같이 한다.\n\n**①** 요금은 다음과 같다.\n")
    assert doc["articles"][0]["amends"] == "" and doc["articles"][0]["children"][0]["amendment_text"]
    # an ordinary article that sets something "as follows" is not an amendment
    doc = parse_text("# 갑\n\n##### 제11조\n\n검정령 제20조제2항에 따라 설치기준을 다음과 같이 한다.\n")
    assert "amends" not in doc["articles"][0]


def test_parent_titles():
    g = enumerate01.guess_parent_title
    assert g("철도산업발전기본법시행령") == "철도산업발전기본법"
    assert g("갑법 시행규칙") == "갑법"
    assert g("고용노동부 소관 비상대비에 관한 법률 시행규칙") == "비상대비에 관한 법률"
    assert g("갑법") is None


def test_notice_form_delegation_issuers():
    from lawlean.graph.refs import Ctx, iter_refs
    ctx = Ctx(law_id="000001", parent_law_id=None, root_law_id=None, article=(1, 0))
    text = ("기준은 행정기관의 장이 정하여 고시하고, 방법은 국토교통부 장관이 정하여 고시하며, 세부 사항은 위원회가 "
            "정하여 고시한다. 한 사항은 공정거래위원회가 정하여 공고한다.")
    got = [(r.extra["issuer"], r.extra["to"]) for r in iter_refs(text, ctx, lambda n: None) if r.kind == "delegation"]
    assert got == [("행정기관의 장", "고시"), ("국토교통부 장관", "고시"), ("위원회", "고시"), ("공정거래위원회", "공고")]
