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
