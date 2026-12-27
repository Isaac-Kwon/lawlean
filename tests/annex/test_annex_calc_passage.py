# SPDX-License-Identifier: Apache-2.0
"""A question answered by words: the cell, item or sentence as it stands, with its place, its items and the notes that
name it, never as a value."""
from lawlean.annex import calc_passage, calc_run

BODY = ("1. 경마장(장외발매소를 포함한다) 2. 투전기를 시설한 장소 3. 골프장. 다만, 다음 각 목의 골프장은 제외한다. 가. 국방부장관이 "
        "감독하는 골프장 나. 2023. 2. 28. 지정한 대중형 골프장 4. 카지노")
NOTE = "비고 1. 제3호의 골프장에는 간이골프장을 포함한다."


def record(**parts):
    return {"id": "A", "title": "과세장소", "tables": [], **parts}


def ask(rec, **query):
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "action", **query}, rec, {"rules": [], "segments": []},
                                True, {}, None)


def entry(text, row):
    return {"block": 0, "row": row, "text": text}


def test_an_item_with_the_items_below_it_and_the_note_that_names_it():
    got = ask(record(other_text=[entry("과세장소(제1조 관련)", 0), entry(BODY, 1)], notes=[entry(NOTE, 2)]), row=["3. 골프장"])
    assert got["status"] == "passage" and got["value"] is None, got
    [p] = got["passages"]
    assert p["text"].startswith("3. 골프장. 다만") and p["place"] == {"item": ["3."]}
    assert [x[:2] for x in p["items"]] == ["가.", "나."] and "2023. 2. 28." in p["items"][1]       # a date is no item
    assert any("제3호" in n for n in p["notes"])
    assert calc_passage.DOUBT in got["doubts"]


def test_several_are_listed_and_many_are_refused():
    two = ask(record(other_text=[entry("1. 골프장 가 2. 골프장 나", 1)]), row=["골프장"])
    assert two["status"] == "passage" and len(two["passages"]) == 2 and any("2 passages fit" in d for d in two["doubts"])
    many = ask(record(other_text=[entry(" ".join(f"{n}. 골프장" for n in range(1, 9)), 1)]), row=["골프장"])
    assert many["status"] == "refused" and "8 passages fit" in many["reason"]


def cell(r, literal, row, column, value=None):
    return {"r": r, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": literal, "row_key": [row],
            "columns": [column], "value": value}


def test_a_sentence_in_a_cell_is_a_passage_and_a_sanction_word_a_value():
    long = "자연재해, 화재 및 보험목적물별로 장관이 정하여 고시하는 질병"
    rec = record(tables=[{"cells": [cell(1, long, "가축", "재해"),
                                    cell(2, "지정취소", "지정", "처분", {"type": "action", "value": "지정취소"}),
                                    cell(3, "부산광역시", "해사고", "지역")]}])
    got = ask(rec, row=["가축"], column=["재해"])
    assert got["status"] == "passage" and got["passages"][0]["text"] == long
    assert got["passages"][0]["place"]["row"] == ["가축"]
    assert ask(rec, row=["지정"], column=["처분"])["value"] == "지정취소"
    assert ask(rec, row=["해사고"], column=["지역"])["value"] == "부산광역시"
    # a number asked of words: the words, and no value
    assert ask(rec, row=["가축"], column=["재해"], unit="num")["status"] == "passage"
    assert ask(rec, row=["가축"], column=["없는 열"])["status"] == "refused"


def test_nothing_is_computed_from_a_passage():
    rec = record(other_text=[entry("1. 골프장", 1)])
    assert ask(rec, row=["골프장"], compute="a")["status"] == "refused"


def test_a_mark_is_no_passage():
    assert ask(record(tables=[{"cells": [cell(1, "○", "사업계획서", "제조")]}]), row=["사업계획서"], column=["제조"])[
        "status"] == "refused"


def test_of_several_long_lists_only_the_heading_and_the_count_are_given():
    body = " ".join(f"{n}. 위반행위 " + " ".join(f"{m}. 항목" for m in "가나다라마바사아자차카") for n in (1, 2))
    got = ask(record(other_text=[entry(body, 1)]), row=["위반행위"])
    assert [(p["items"], p["items_below"]) for p in got["passages"]] == [([], 11), ([], 11)], got
    [one] = ask(record(other_text=[entry(body.split(" 2. ")[0], 1)]), row=["위반행위"])["passages"]
    assert len(one["items"]) == one["items_below"] == 11


def test_asked_for_a_number_no_cell_of_several_figures_or_of_a_row_with_a_case_left_out():
    rec = record(tables=[{"cells": [cell(1, "100 (50)", "거. 연락", "1차"), cell(2, "73", "손가락", "번호"),
                                    cell(3, "1만원", "검사(증서 발급은 제외한다)", "1차")]}])
    assert ask(rec, row=["거."], column=["1차"], unit="원")["status"] == "refused"
    assert ask(rec, row=["검사"], column=["1차"], unit="원")["status"] == "refused"
    assert ask(rec, row=["손가락"], column=["번호"], unit="num")["status"] == "passage"
