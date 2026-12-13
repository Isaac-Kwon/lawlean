# SPDX-License-Identifier: Apache-2.0
"""Q3.1: administrative rules -> statute provisions, on the public noise/vibration network notice."""
from lawlean.quality import gosi

INDEX = {"소음ㆍ진동관리법": "000001", "소음ㆍ진동관리법시행규칙": "000002", "행정규제기본법": "000003"}


def resolve(name):
    return INDEX.get(name.replace("·", "ㆍ").replace(" ", ""))


NETWORK = """# 소음·진동측정망 설치 계획

  1\\. 설치목적
  전국적인 소음ㆍ진동의 실태를 파악하여 정책 수립의 기초자료로 활용

  2\\. 법적근거
○「소음ㆍ진동관리법」제4조(측정망 설치계획의 결정ㆍ고시) 및 같은 법 시행규칙 제7조(측정망 설치계획의 고시)

  3\\. 측정지점
○ 「행정규제기본법」 제8조 를 언급하지만 근거가 아님
"""


def test_declared_block_of_network_notice():
    got = gosi.extract("R71668", NETWORK, resolve)
    assert [c["dst"] for c in got] == ["L000001.A4", "L000002.A7"]
    assert {c["source"] for c in got} == {"declared"}


def test_purpose_sentence_with_document_alias():
    body = ('제1조(목적) 이 고시는 「소음ㆍ진동관리법」(이하 "법"이라 한다) 제4조의2 및 같은 법 시행규칙 제7조의2제4항에 따라 '
            "필요한 사항을 정함을 목적으로 한다.\n제2조(재검토) 「행정규제기본법」 제8조에 따라 검토한다.")
    got = gosi.extract("R1", body, resolve)
    assert [c["dst"] for c in got] == ["L000001.A4_2", "L000002.A7_2.P4"]
    assert got[0]["source"] == "purpose"


def test_prose_mentioning_legal_basis_is_not_a_heading():
    assert gosi.basis_blocks("  법적 근거없이 업계 자체적으로 평가한다.") == []


def test_supplementary_provisions_are_ignored():
    assert gosi.extract("R1", "부 칙\n이 고시는 「행정규제기본법」 제8조에 따른 목적으로 한다.", resolve) == []


def test_nearest_existing_unit():
    units = {"L1.A4", "L1.A4.P1"}
    assert gosi.nearest_existing("L1.A4.P1", units) == "L1.A4.P1"
    assert gosi.nearest_existing("L1.A4.P9", units) == "L1.A4"
    assert gosi.nearest_existing("L1.A5.P1", units) is None
