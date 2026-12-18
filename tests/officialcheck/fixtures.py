# SPDX-License-Identifier: Apache-2.0
"""A tiny graph run and law.go.kr cache for the officialcheck tests. Invented data, not real answers."""
import json
from pathlib import Path


def lines(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def answer(cache: Path, rel: str, doc) -> None:
    p = cache / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def law(uid, title, kind="법률", parent=None, mst=100, file=""):
    from lawlean.corpus.ids import normalize_title
    return {"uid": uid, "law_id": uid[1:], "mst": mst, "title": title, "title_norm": normalize_title(title),
            "kind": kind, "parent_uid": parent, "file": file}


def unit(uid, text):
    return {"uid": uid, "law_uid": uid.split(".")[0], "kind": "article", "text": text}


def ref(src, surface, text, dst=None, law_name=None, via="internal"):
    return {"src": src, "kind": "ref", "via": via, "surface": surface, "start": text.index(surface), "dst": dst,
            "law_name": law_name}


ACT, DECREE, OTHER = "L000001", "L000002", "L000003"


def graph(dest: Path) -> Path:
    laws = [law(ACT, "가나다에 관한 법률"), law(DECREE, "가나다에 관한 법률 시행령", "대통령령", ACT), law(OTHER, "새이름법")]
    t1 = "가나법 제3조를 따른다."                         # bare short name, read as own article
    t2 = "「가나법」 제5조를 적용한다."                    # bracketed short name, not resolved
    t3 = "「옛이름법」 제2조에 따른다."                    # old title, unresolved
    t4 = "구 「옛이름법」 제2조에 따른다."                 # historical reference
    units = [unit("L000003.A1", t1), unit("L000003.A2", t2), unit("L000003.A3", t3), unit("L000003.A4", t4),
             unit("L000001.A3", "본문")]
    edges = [ref("L000003.A1", "제3조", t1, dst="L000003.A3"),
             ref("L000003.A2", "「가나법」 제5조", t2, law_name="가나법", via="ext"),
             ref("L000003.A3", "「옛이름법」 제2조", t3, law_name="옛이름법", via="ext"),
             ref("L000003.A4", "「옛이름법」 제2조", t4, law_name="옛이름법", via="ext")]
    lines(dest / "laws.jsonl", laws)
    lines(dest / "units.jsonl", units)
    lines(dest / "edges.jsonl", edges)
    return dest


def version(law_id, title, promulgated, short="", effective=None, serial="1"):
    return {"법령ID": law_id, "법령명한글": title, "법령약칭명": short, "법령일련번호": serial,
            "공포일자": promulgated, "시행일자": effective or promulgated}


def names_cache(cache: Path) -> Path:
    answer(cache, "lsAbrv/all.json", {"LawSearch": {"law": [version("000001", "가나다에 관한 법률", "20200101", "가나법")]}})
    answer(cache, "lawList/all-p1.json", {"LawSearch": {"law": version("000003", "새이름법", "20210101")}})
    answer(cache, "eflawList/all-p1.json", {"LawSearch": {"law": [
        version("000003", "옛이름법", "20100101", serial="2"), version("000003", "새이름법", "20210101", serial="3"),
        version("000003", "먼훗날법", "20260101", effective="20990101", serial="4")]}})
    return cache


def term(name, *entries):
    """One lstrm answer: entries are (dictionary code, definition, source title or None)."""
    sources = [f"{s}[법률 제1호, 2026.1.1., 일부개정]" for c, _, s in entries if c == "011402"]
    doc = {"법령용어코드": [c for c, _, _ in entries], "법령용어정의": [d for _, d, _ in entries],
           "법령용어명_한글": [name] * len(entries)}
    if sources:
        doc["출처"] = sources if len(sources) > 1 else sources[0]
    if len(entries) == 1:
        doc = {k: v[0] if isinstance(v, list) else v for k, v in doc.items()}
    return {"LsTrmService": doc}


def terms_cache(cache: Path) -> Path:
    s = "011402"
    answer(cache, "lstrm/a.json", term("시설", (s, "건물과 그 부속물을 말한다. &lt;개정 2020.1.1&gt;", "가나다에 관한 법률"),
                                      (s, "선박에 싣는 장비를 말한다.", "새이름법"),
                                      ("011403", "facility", None)))
    answer(cache, "lstrm/b.json", term("기관", (s, "국가기관을 말한다.", "가나다에 관한 법률"),
                                      (s, "국가 기관을 말한다.", "새이름법")))
    answer(cache, "lstrm/c.json", term("사업자", (s, "사업을 하는 자를 말한다.", "가나다에 관한 법률"),
                                        (s, "「가나다에 관한 법률」 제2조제1호에 따른 사업자를 말한다.", "새이름법")))
    answer(cache, "lstrm/d.json", term("협회", (s, "법 제3조의 협회를 말한다.", "가나다에 관한 법률"),
                                      (s, "법 제4조에 따라 설립한 협회를 말한다.", "가나다에 관한 법률 시행령")))
    answer(cache, "lstrm/e.json", {"Law": "일치하는 법령용어가 없습니다."})
    return cache


def annex_row(number, kind="별표", title="표", **ids):
    return {"별표번호": number, "별표종류": kind, "별표명": title, **ids}


def annex_workspace(graph_dir: Path, cache: Path, data: Path):
    """An act, its decree and one ordinance with annex references, and the three official lists."""
    laws = [law(ACT, "가나다에 관한 법률"), law(DECREE, "가나다에 관한 법률 시행령", "대통령령", ACT, mst=200)]
    units = [unit("L000001.A1", "별표 1 및 별표 2에 따른다. 별지 제1호서식을 쓴다. 별표 3과 별표 1의2를 본다."),
             unit("L000002.A1", "법 별표 4에 따른다. 「없는법」 별표 1도 같다. 이 영 별표 1을 본다.")]
    lines(graph_dir / "laws.jsonl", laws)
    lines(graph_dir / "units.jsonl", units)
    lines(graph_dir / "docs_ordinance.jsonl", [{"uid": "O9", "file": "a/본문.md"}])
    lines(graph_dir / "units_ordinance.jsonl", [unit("O9.A1", "별표 2를 적용한다. 「가나다에 관한 법률」 별표 1에 따른다.")])
    path = data / "ordinance-kr" / "a" / "본문.md"
    path.parent.mkdir(parents=True)
    path.write_text("---\n자치법규일련번호: '555'\n---\n", encoding="utf-8")
    act = dict(관련법령ID="000001", 관련법령일련번호="100")
    answer(cache, "licbyl/all-p1.json", {"licBylSearch": {"licbyl": [
        annex_row("000100", **act), annex_row("000200", title="삭제 <2020.1.1.>", **act),
        annex_row("000100", "서식", **act),
        annex_row("000100", 관련법령ID="000002", 관련법령일련번호="199")]}})
    answer(cache, "ordinList/all-p1.json", {"OrdinSearch": {"law": {"자치법규ID": "9", "자치법규일련번호": "555"}}})
    # the shape of ordinance rows: 별표번호 is the upload's sequence number, 별표종류 서식; only the title says what it is
    ord_row = lambda number, title: annex_row(number, "서식", title, 관련자치법규일련번호="555")
    answer(cache, "ordinbyl/all-p1.json", {"licBylSearch": {"ordinbyl": [
        ord_row("000100", "[별표 1] 가 기준"), ord_row("000200", "[별지 제1호서식] 나 신청서")]}})


def everyday_cache(cache: Path) -> Path:
    """dlytrmList (3 everyday terms) and dlytrmRlt answers for two of them (one link, one without a link)."""
    answer(cache, "dlytrmList/all.json", {"dlytrmSearch": {"일상용어": [
        {"id": "1", "일상용어명": "가게", "출처": ""}, {"id": "2", "일상용어명": "협회", "출처": ""},
        {"id": "3", "일상용어명": "쓰레기", "출처": ""}]}})
    answer(cache, "dlytrmRlt/a.json", {"dlytrmRltService": {"일상용어": {"id": "1", "일상용어명": "가게", "연계용어": [
        {"id": "1", "용어관계": "동의어", "법령용어명": "시설"}, {"id": "2", "용어관계": "연관어", "법령용어명": "없는말"}]}}})
    answer(cache, "dlytrmRlt/b.json", {"dlytrmRltService": {"일상용어": {"id": "3", "일상용어명": "쓰레기", "출처": ""}}})
    return cache


def grounding(path: Path) -> Path:
    rows = [{"key": "L000001.A1", "law": ACT, "status": "accepted", "term": t, "where": w, "field": "subject"}
            for t, w in (("시설", "not_in_law"), ("시설", "not_in_law"), ("가게", "not_in_law"), ("협회", "not_in_law"),
                         ("외계어", "not_in_law"), ("기관", "elsewhere_in_law"))]
    rows.append({"key": "L000003.A1", "law": OTHER, "status": "rejected", "term": "사업자", "where": "not_in_law"})
    rows.append({"key": "L000003.A2", "law": OTHER, "status": "accepted", "term": "기관", "where": "not_in_law"})
    lines(path, rows)
    return path
