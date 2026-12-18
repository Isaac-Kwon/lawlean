# SPDX-License-Identifier: Apache-2.0
"""A tiny graph run and law.go.kr cache for the interpretation tests. Invented data in the shape of the real answers."""
import json
from pathlib import Path

from lawlean.corpus.ids import normalize_title



def lines(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def answer(cache: Path, rel: str, doc) -> None:
    p = cache / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def law(uid, title, kind="법률", parent=None, mst=100):
    return {"uid": uid, "law_id": uid[1:], "mst": mst, "title": title, "title_norm": normalize_title(title), "kind": kind,
            "parent_uid": parent, "file": ""}


def unit(uid, text):
    return {"uid": uid, "law_uid": uid.split(".")[0], "kind": "article", "text": text}


PIPA, LABOR, FOOD, GONE = "L011357", "L001234", "L005678", "L009999"


def graph(dest: Path) -> Path:
    laws = [law(PIPA, "개인정보 보호법"), law(LABOR, "근로기준법"), law(FOOD, "식품위생법"),
            law("L000777", "개인정보 보호법 시행령", "대통령령", PIPA)]
    units = [unit(f"{PIPA}.A15", "제15조(수집ㆍ이용) 개인정보처리자는"), unit(f"{PIPA}.A15.P1", "① 개인정보처리자는"),
             unit(f"{PIPA}.A15.P1.I3", "3. 계약의 이행"), unit(f"{PIPA}.A17", "제17조(제공)"),
             unit(f"{PIPA}.A17.P1", "① 제공"), unit(f"{PIPA}.A18", "제18조(목적 외)"), unit(f"{PIPA}.A18.P5", "⑤ 제한 요청"),
             unit(f"{PIPA}.A20", "삭제 <2020. 2. 4.>"), unit(f"{PIPA}.A28_8", "제28조의8(국외 이전)"), unit(f"{PIPA}.A28_8.P1", "① 국외"),
             unit(f"{PIPA}.A28_8.P1.I5", "5. 인정"), unit(f"{PIPA}.A64_2", "제64조의2"),
             unit(f"{LABOR}.A81", "제81조(요양보상)"), unit(f"{LABOR}.A90", "제90조(보상 면제)"),
             unit(f"{FOOD}.A1", "제1조"), unit(f"{FOOD}.A2", "제2조"), unit("L000777.A3", "제3조")]
    for u in units:
        u["kind"] = "article" if u["uid"].count(".") == 1 else "paragraph"
    lines(dest / "laws.jsonl", [{**l, "ministries": ["개인정보보호위원회"] if l["uid"] in (PIPA, "L000777") else
                                 ["고용노동부"] if l["uid"] == LABOR else ["식품의약품안전처"]} for l in laws])
    lines(dest / "units.jsonl", units)
    lines(dest / "edges.jsonl", [])
    return dest


def expc(cache: Path, serial: str, title: str, question: str, date: str, body="법제처", answer_text="회답입니다."):
    answer(cache, f"expc/{serial}.json", {"ExpcService": {"안건명": title, "질의요지": question, "해석일자": date, "해석기관명": body,
                                                          "법령해석례일련번호": serial, "안건번호": "05-0001", "회답": answer_text,
                                                          "이유": "이유입니다.", "해석기관코드": "1170000"}})


def ministry(cache: Path, target: str, serial: str, title: str, related: str, date: str, body: str, question="질의"):
    answer(cache, f"{target}/{serial}.json", {"CgmExpcService": {"안건명": title, "질의요지": question, "관련법령": related,
                                                                 "해석일자": date, "해석기관명": body, "법령해석일련번호": serial,
                                                                 "회답": "답변", "해석기관코드": "1352000"}})


def version(law_id, title, promulgated, kind="일부개정", effective=None, ministry="", serial="1"):
    return {"법령ID": law_id, "법령명한글": title, "법령일련번호": serial, "공포일자": promulgated,
            "시행일자": effective or promulgated, "제개정구분명": kind, "소관부처명": ministry, "법령약칭명": ""}


def cache(root: Path) -> Path:
    expc(root, "1001", "「개인정보 보호법」 제15조제1항제3호의 계약 이행", "「개인정보 보호법」 제15조제1항제3호에서 계약의 이행이란 무엇인지", "20120601")
    expc(root, "1002", "「개인정보 보호법」 제15조 및 같은 법 제17조", "수집과 제공", "20150301")
    expc(root, "1003", "「근로기준법」 제81조와 「산업재해보상보험법」 제48조", "근로기준법 제90조에 따라", "20061027")
    expc(root, "1004", "「개인정보 보호법」 제28조의8제1항제5호 적격성 인정", "국외 이전 시 인정", "20240101")
    expc(root, "1005", "「개인정보 보호법」 제20조의 통지", "삭제된 조문", "20100101")
    expc(root, "1006", "「옛개인정보법」 제3조", "개명 전 이름", "20100101")
    ministry(root, "mohwCgmExpc", "2001", "청소년 식품 문의", "식품위생법 제2조 / 청소년보호법 제24조제2항", "20230301", "보건복지부")
    ministry(root, "mfdsCgmExpc", "3001", "식품 표시", "식품위생법  제1조(목적) / 식품위생법 제2조(정의)", "20220101", "식품의약품안전처")
    ministry(root, "mohwCgmExpc", "2002", "기타", "기타", "", "보건복지부")
    ministry(root, "moelCgmExpc", "4001", "근로", "「근로기준법」 제90조", "20180101", "고용노동부")
    answer(root, "lawList/all.json", {"LawSearch": {"law": [
        version("011357", "개인정보 보호법", "20260908", ministry="개인정보보호위원회"),
        version("001234", "근로기준법", "20250101", ministry="고용노동부"), version("005678", "식품위생법", "20250101", ministry="식품의약품안전처"),
        version("000777", "개인정보 보호법 시행령", "20250101", ministry="개인정보보호위원회")]}})
    answer(root, "eflawList/all.json", {"LawSearch": {"law": [
        version("011357", "개인정보 보호법", "20110329", "제정", serial="10"), version("011357", "옛개인정보법", "20080101", serial="9"),
        version("011357", "개인정보 보호법", "20200204", "전부개정", serial="11"), version("011357", "개인정보 보호법", "20230915", serial="12"),
        version("011357", "개인정보 보호법", "20990101", serial="13"),
        version("001234", "근로기준법", "20000101", "제정", serial="20"), version("001234", "근로기준법", "20250101", serial="21"),
        version("005678", "식품위생법", "20100101", "제정", serial="30")]}})
    answer(root, "eflaw/12-20230915.json", {"법령": {"기본정보": {"법령ID": "011357", "시행일자": "20230915"}, "조문": {"조문단위": [
        {"조문번호": "15", "조문가지번호": "", "조문여부": "조문", "조문변경여부": "Y", "조문시행일자": "20230915"},
        {"조문번호": "17", "조문가지번호": "", "조문여부": "조문", "조문변경여부": "N", "조문시행일자": "20200204"},
        {"조문번호": "2", "조문가지번호": "", "조문여부": "전문", "조문변경여부": "Y"}]}}})
    answer(root, "baiPvcs/1.json", {"BaiPvcsService": {"의견서명": "개인정보 제공 가능 여부", "접수번호": "24-001", "개요": "「개인정보 보호법」 제17조 관련",
                                                       "감사원사전컨설팅의견서일련번호": "1", "종합의견": "「개인정보 보호법」 제17조제1항에 따라 제공할 수 있다고 판단된다.",
                                                       "신청기관명": "A공사", "회답일자": "2024.03.01", "판단기준": "「개인정보 보호법」 제15조"}})
    answer(root, "baiPvcs/2.json", {"BaiPvcsService": {"의견서명": "근로 수당", "접수번호": "24-002", "개요": "x",
                                                       "감사원사전컨설팅의견서일련번호": "2", "종합의견": "「근로기준법」 제90조에 따라 지급할 수 없다.",
                                                       "신청기관명": "B공사", "회답일자": "2024.05.01"}})
    return root
