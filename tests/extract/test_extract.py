# SPDX-License-Identifier: Apache-2.0
"""Rule extractors on small made-up provisions."""
from lawlean.extract import compare, delegation, fill, gosi, money, mutatis, sanction, templates
from lawlean.extract.units import Article, Laws

LAWS = Laws([{"uid": "L000001", "law_id": "000001", "title": "갑법", "title_norm": "갑법", "status": "시행"}])


def node(kind, num, text, *children):
    return {"kind": kind, "num": num, "branch": 0, "text": text, "children": list(children)}


def article(num, text="", *children):
    return Article(LAWS, "L000001", node("article", num, text, *children))


def test_money():
    assert money.won("1억5천만") == 150_000_000
    assert money.won("2천500만") == 25_000_000
    assert [w for *_, w in money.amounts("1천만원 이하 또는 1,000원")] == [10_000_000, 1000]


def test_sanction_items():
    art = article(9, "",
                  node("paragraph", 1, "다음 각 호의 어느 하나에 해당하는 자는 1년 이하의 징역 또는 1천만원 이하의 벌금에 처한다.",
                       node("item", 1, "1. 제3조를 위반하여 영업한 자"),
                       node("item", 2, "2. 거짓이나 그 밖의 부정한 방법으로 등록한 자")))
    rows = sanction.extract(art)
    assert [r["unit"].rsplit(".", 1)[1] for r in rows] == ["I1", "I2"]
    first = rows[0]
    assert first["by"] == "rule" and first["category"] == "형벌" and first["status"] == "decided"
    assert {a["kind"] for a in first["amounts"]} == {"won", "term"}
    assert [x["uid"] for x in first["breach"]["refs"]] == ["L000001.A3"]
    assert rows[1]["status"] == "undecided" and rows[1]["why"]


def test_mutatis_substitution_pairs():
    pairs, ok = mutatis.substitutions('이 경우 "허가"는 "등록"으로, "장관"은 "시장"으로 본다.')
    assert ok and pairs == [["허가", "등록"], ["장관", "시장"]]


def test_mutatis_record():
    rows = mutatis.extract(article(5, "제2항의 신청에 관하여는 제3조부터 제4조까지를 준용한다."), [(3, 0), (4, 0)])
    assert rows and rows[0]["by"] == "rule" and rows[0]["targets"]
    assert not mutatis.extract(article(6, "제3조를 준용하고 있는 시설은 신고하여야 한다."))


def test_connective():
    assert templates.connective("다음 각 호의 어느 하나에 해당하는 자") == "OR"
    assert templates.connective("다음 각 호의 어느 하나에도 해당하지 아니하는 자") == "NOR"
    assert templates.connective("다음 각 호의 요건을 모두 갖춘 자") == "AND"
    assert templates.connective("다음 각 호의 사항을 적어야 한다") == "ENUM"
    assert templates.connective("그 밖의 경우") is None


def test_deeming_scope():
    text = ("위원회의 위원 중 공무원이 아닌 위원은 「형법」 제127조 및 제129조부터 제132조까지의 규정을 "
            "적용할 때에는 공무원으로 본다.")
    row, = templates.deeming_official(article(7, text))
    assert row["status"] == "decided"
    assert [u.rsplit("A", 1)[1] for u in row["scope_uids"]] == ["127", "129", "130", "131", "132"]


def test_delegation_object():
    row, = delegation.extract(article(8, "신청의 절차 및 방법 등에 필요한 사항은 대통령령으로 정한다."))
    assert row["instrument"] == "대통령령" and row["what"] == "신청의 절차 및 방법 등에 필요한 사항"
    row, = delegation.extract(article(8, "시장은 조례로 정하는 바에 따라 감면할 수 있다."))
    assert row["what"] == "방법ㆍ절차 (조례로 정하는 바)"


def test_gosi_resolve_and_place():
    index = gosi.admrule_index([{"행정규칙일련번호": "10", "행정규칙ID": "7", "행정규칙명": "가 고시"},
                                {"행정규칙일련번호": "11", "행정규칙ID": "8", "행정규칙명": "나 고시"},
                                {"행정규칙일련번호": "12", "행정규칙ID": "9", "행정규칙명": "나 고시"}])
    assert gosi.resolve({"serial": "10", "title": "x"}, index)["dst_law"] == "R7"
    assert gosi.resolve({"serial": "0", "title": "가 고시"}, index)["resolved_by"] == "name"
    assert gosi.resolve({"serial": "0", "title": "나 고시"}, index)["status"] == "undecided"
    units = {"L000001.A2", "L000001.A2.P1"}
    assert gosi.source_unit("L000001", "2", "제2조제1항", units) == ("L000001.A2.P1", "unit")
    texts = {"L000001.A2": "장관이 정하여 고시한다", "L000001.A2.P1": "신고하여야 한다"}
    assert gosi.place("L000001.A2.P1", "장관이 정하여 고시", texts) == ("L000001.A2", True)


def test_compare_and_fill_keep_the_original():
    art = article(9, "제3조를 위반한 자에게는 100만원 이하의 과태료를 부과한다.")
    records = sanction.extract(art)
    assert [d["difference"] for d in compare.compare(records, {})] == ["no_model_sanction"]
    answer = {"vocab": [], "sanctions": []}
    filled, added = fill.fill(answer, {"sanctions": records}, {"sanctions"})
    assert added == {"sanctions": 1} and filled["sanctions"][0]["by"] == "rule"
    assert answer == {"vocab": [], "sanctions": []}


def _breach_uids(text):
    art = article(49, "", node("paragraph", 1, "다음 각 호의 어느 하나에 해당하는 자는 징역에 처한다.", node("item", 1, text)))
    rows = sanction.extract(art)
    assert len(rows) == 1
    return [r["uid"] for r in rows[0]["breach"]["refs"]]


def test_relative_citation_same_article_forms():
    # "동조제N항", "동조 제N항" and "같은 조 제N항" point at the article cited before, never at the sanctioned one
    assert _breach_uids("제36조제1항의 규정을 위반한 자, 동조제2항의 규정을 위반한 자") == ["L000001.A36.P1", "L000001.A36.P2"]
    assert _breach_uids("제3조제1항 또는 동조 제3항을 위반한 자") == ["L000001.A3.P1", "L000001.A3.P3"]
    assert _breach_uids("제27조제1항을 위반한 자 또는 같은 조 제2항을 위반하여 채취한 자") == ["L000001.A27.P1", "L000001.A27.P2"]


def test_relative_citation_bare_paragraph_after_cited_article():
    # the sanctioned article A49 has no paragraph 3 here, so the bare paragraph continues article 27
    assert _breach_uids("제27조제1항을 위반하여 검진을 하지 아니한 자 또는 같은 조 제2항을 위반하여 채취하거나 제3항을 위반하여 "
                        "난자를 채취한 자") == ["L000001.A27.P1", "L000001.A27.P2", "L000001.A27.P3"]
    # when the sanctioned article has that paragraph, the reading stays with the resolver
    art = article(49, "", node("paragraph", 1, "다음 각 호의 어느 하나에 해당하는 자는 징역에 처한다.",
                               node("item", 1, "제27조제1항을 위반한 자 또는 제2항을 위반한 자")),
                  node("paragraph", 2, "가"))
    assert [r["uid"] for r in sanction.extract(art)[0]["breach"]["refs"]] == ["L000001.A27.P1", "L000001.A49.P2"]


def test_range_in_unresolved_law_lists_no_units():
    from lawlean.extract import refchain

    class R:
        law_id, law_name, parts = "X「갑법」", "갑법", [("article", 3, 0)]

    class S(R):
        parts = [("article", 5, 0)]

    assert refchain._between(article(9), R(), S(), [(3, 0), (4, 0), (5, 0)]) == []


MONEY_TABLE = [
    ("1천500만원", 15_000_000), ("1억5천만원", 150_000_000), ("3천만원", 30_000_000), ("2백만원", 2_000_000),
    ("1,500만원", 15_000_000), ("1천5백만원", 15_000_000), ("10억원", 1_000_000_000), ("5천원", 5000),
    ("백만원", 1_000_000), ("천만원", 10_000_000), ("일천만원", 10_000_000), ("오백만원", 5_000_000),
    ("1천 500만원", 15_000_000), ("1억 5천만원", 150_000_000), ("이십만원", 200_000), ("일억오천만원", 150_000_000),
    ("1,000원", 1000), ("500원", 500),
]


def test_money_table():
    from lawlean.lean import quantity
    for text, want in MONEY_TABLE:
        assert [w for *_, w in money.amounts(text)] == [want], text
        assert money.won(text[:-1]) == want, text
    for text, want in MONEY_TABLE:       # the numeric parser used by the IR/anchor side agrees on digit forms
        if text[0].isdigit() or text[0] in "백천":
            assert int(quantity.number(text[:-1])) == want, text


def test_money_range_and_context():
    got = [w for *_, w in money.amounts("500만원 이상 1천500만원 이하의 과태료, 1억5천만원 이하의 벌금")]
    assert got == [5_000_000, 15_000_000, 150_000_000]
    assert money.amounts("만원") == []
