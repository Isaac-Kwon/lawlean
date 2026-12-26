#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 1: enumerate statutes and their units (article / paragraph / item / sub-item).

Input: path to the legalize-kr repository (the directory containing kr/).
Output (--out):
  laws.jsonl              one line per law (uid, 법령ID, title, kind, parent law, counts …)
  units.jsonl             one line per unit (uid, parent uid, Korean label, text …)
  parsed/{uid}.json       full parse tree per law (including 부칙)
  enumerate_report.json   parse anomalies (empty articles, numbering reversals …)

Usage:
  python scripts/01_enumerate.py --repo /path/to/legalize-kr --out out
  python scripts/01_enumerate.py --repo ... --out out --workers 8   # directories parsed in 8 processes (0 = min(8, CPUs),
                                                                    # 1 = serial); the output is identical for any count

[한국어]
1단계: 법령·조문 열거.

입력: legalize-kr 저장소 경로 (kr/ 를 포함하는 디렉터리)
출력 (--out 디렉터리):
  laws.jsonl     법령 1건당 1줄 (uid, 법령ID, 제목, 구분, 상위법, 조문수 ...)
  units.jsonl    조/항/호/목 1건당 1줄 (uid, 상위 uid, 한글 표기, 본문 ...)
  parsed/{uid}.json   법령별 전체 파싱 트리 (부칙 포함)
  enumerate_report.json  파싱 이상치 통계 (빈 조문, 번호 역행 등)

사용:
  python scripts/01_enumerate.py --repo /path/to/legalize-kr --out out
  python scripts/01_enumerate.py --repo ... --out out --only 민법 --only 개인정보보호법
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.platform import log, parallel  # noqa: E402

from lawlean.corpus.ids import label_ko, law_uid, make_uid, normalize_title  # noqa: E402
from lawlean.corpus import unitdates, unitdates_clause  # noqa: E402
from lawlean.corpus.parse import parse_file  # noqa: E402
from lawlean.quality import dates  # noqa: E402
from lawlean.corpus.parents import fix_parents  # noqa: E402

# "X 시행령", "X시행령" (older titles have no space), "○○부 소관 X 시행규칙" (one rule per ministry)
RE_SUBORDINATE = re.compile(r"^(?:[가-힣]+(?:부|처|청|위원회) 소관\s+)?(?P<parent>.+?)\s*(?:시행령|시행규칙)$")


def guess_parent_title(title: str) -> str | None:
    m = RE_SUBORDINATE.match(title)
    return m.group("parent") if m and m.group("parent") else None


def walk_units(law_id: str, law_title: str, article: dict, out: list[dict]) -> None:
    def rec(node: dict, parts: list[tuple[str, int, int]], parent_uid: str, ko: str) -> None:
        p = parts + [(node["kind"], node["num"], node["branch"])]
        uid = make_uid(law_id, p)
        label = ko + label_ko(node["kind"], node["num"], node["branch"])
        out.append({
            "uid": uid,
            "parent": parent_uid,
            "law_uid": law_uid(law_id),
            "kind": node["kind"],
            "label_ko": f"{law_title} {label}",
            "title": node.get("title", ""),
            "text": node["text"],
            "deleted": node["deleted"],
            "tags": node["tags"],
            "path": node.get("path", {}) if node["kind"] == "article" else None,
            "n_children": len(node["children"]),
            # an amending act's article: the wording below its instruction is the amended law's (parse.py)
            **({"amends": node["amends"]} if "amends" in node else {}),
            **({"amendment_text": True} if node.get("amendment_text") else {}),
        })
        for c in node["children"]:
            rec(c, p, uid, label)

    rec(article, [], law_uid(law_id), "")


def check_order(articles: list[dict]) -> list[str]:
    """조문 번호가 역행/중복되는 곳을 보고 (파싱 오류 탐지용)."""
    issues, prev, seen = [], (0, 0), set()
    for a in articles:
        key = (a["num"], a["branch"])
        if key in seen:
            issues.append(f"중복 {a['label']}")
        elif key < prev:
            issues.append(f"역행 {a['label']} (이전 제{prev[0]}조의{prev[1]})")
        seen.add(key)
        prev = max(prev, key)
    return issues


REPO: Path | None = None
ART_ROWS: list[dict] = []     # official article dates (unit_dates.jsonl rows); empty = units are written as before
REF_DATE: str = unitdates.DATE


def _init(repo: Path, art_rows: list[dict] | None = None, ref_date: str = unitdates.DATE) -> None:
    global REPO, ART_ROWS, REF_DATE
    REPO = repo
    ART_ROWS = art_rows or []
    REF_DATE = ref_date


def read_article_rows(path: Path) -> list[dict]:
    """Rows of a unit_dates.jsonl (official_article_dates); nothing is fetched."""
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def parse_dir(d: Path) -> dict:
    """Parse every law file of one kr/ directory: the rows and texts the parent writes, in file order."""
    res: dict = {"files": 0, "errors": [], "order_issues": {}, "empty_articles": 0, "kinds": Counter(),
                 "say": [], "units": [], "parsed": [], "laws": []}
    unit_lines: list[str] = []
    for f in sorted(d.glob("*.md")):
        res["files"] += 1
        try:
            doc = parse_file(f)
        except Exception as e:  # noqa: BLE001
            res["errors"].append({"file": str(f), "error": repr(e)})
            continue
        meta = doc["meta"]
        res["say"].append(f"[열거] {meta.get('제목')} 조문 {len(doc['articles'])}")
        law_id = str(meta.get("법령ID", "")).strip()
        if not law_id:
            res["errors"].append({"file": str(f), "error": "법령ID 없음"})
            continue
        title = str(meta.get("제목", ""))
        uid = law_uid(law_id)
        units: list[dict] = []
        for a in doc["articles"]:
            walk_units(law_id, title, a, units)
        if ART_ROWS:    # XW1: optional `in_force` / `effective` from the article dates (additive)
            clauses = unitdates_clause.clauses_of_doc(doc, uid)    # XK1c: 항/호-level dates from the 부칙
            unitdates.annotate(units, unitdates.flag_units(units, ART_ROWS, None, REF_DATE, clauses or None))
        for u in units:
            unit_lines.append(json.dumps(u, ensure_ascii=False) + "\n")
            res["kinds"][u["kind"]] += 1
        n_art = len(doc["articles"])
        n_del = sum(a["deleted"] for a in doc["articles"])
        issues = check_order(doc["articles"])
        if issues:
            res["order_issues"][uid] = issues[:10]
        res["empty_articles"] += sum(1 for a in doc["articles"] if not a["text"] and not a["children"])
        res["laws"].append({
            "uid": uid,
            "law_id": law_id,
            "mst": meta.get("법령MST"),
            "title": title,
            "title_norm": normalize_title(title),
            "original_title": meta.get("원본제목"),
            "kind": meta.get("법령구분"),
            "ministries": meta.get("소관부처") or [],
            **dates.meta_dates(meta),
            "status": meta.get("상태"),
            "file": str(f.relative_to(REPO)),
            "dir": d.name,
            "parent_title": guess_parent_title(title),
            "n_articles": n_art,
            "n_deleted_articles": n_del,
            "n_units": len(units),
            "n_buchik_blocks": len(doc["buchik"]),
            "n_attachments": len(meta.get("첨부파일") or []),
        })
        doc["uid"] = uid
        res["parsed"].append((uid, json.dumps(doc, ensure_ascii=False, default=str)))
    res["units"] = "".join(unit_lines)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--only", action="append", default=[], help="kr/ 아래 디렉터리 이름 (반복 가능)")
    ap.add_argument("--unit-dates", type=Path, help="unit_dates.jsonl of official_article_dates: units get optional "
                    "in_force/effective keys (no file: units.jsonl is unchanged). [한국어] 조문별 공식 시행일 파일")
    ap.add_argument("--date", help="reference date YYYYMMDD for --unit-dates (default: the corpus pin date)")
    parallel.add_args(ap)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    art_rows = read_article_rows(args.unit_dates) if args.unit_dates else []
    ref_date = args.date or unitdates.DATE

    root = args.repo / "kr"
    dirs = [root / d for d in args.only] if args.only else sorted(p for p in root.iterdir() if p.is_dir())
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "parsed").mkdir(exist_ok=True)

    laws: list[dict] = []
    report: dict = {"files": 0, "errors": [], "order_issues": {}, "empty_articles": 0, "kinds": Counter()}
    units_f = (args.out / "units.jsonl").open("w", encoding="utf-8")
    parsed_dir = args.out / "parsed"

    # one directory per task; the parent writes in sorted directory order whatever the worker count, so the
    # files and the report are byte-identical for --workers 1 and N
    for res in parallel.pmap(parse_dir, dirs, args.workers, initializer=_init, initargs=(args.repo, art_rows, ref_date),
                             desc="법령 디렉터리", unit="개"):
        report["files"] += res["files"]
        report["errors"].extend(res["errors"])
        report["order_issues"].update(res["order_issues"])
        report["empty_articles"] += res["empty_articles"]
        report["kinds"].update(res["kinds"])
        for msg in res["say"]:
            log.say(2, msg)
        units_f.write(res["units"])
        for uid, text in res["parsed"]:
            (parsed_dir / f"{uid}.json").write_text(text, encoding="utf-8")
        laws.extend(res["laws"])
    units_f.close()

    # 상위법 연결 (제목 기준: 'X 시행령' -> 'X', 'X 시행규칙' -> 'X 시행령' 우선, 없으면 'X')
    by_title = {l["title_norm"]: l["uid"] for l in laws}
    for l in laws:
        l["parent_uid"] = None
        pt = l["parent_title"]
        if pt:
            cands = [pt + " 시행령", pt] if l["title"].endswith("시행규칙") else [pt]
            for c in cands:
                if normalize_title(c) in by_title:
                    l["parent_uid"] = by_title[normalize_title(c)]
                    break
            l["law_uid_root"] = by_title.get(normalize_title(pt))
    fix_parents(laws)      # several laws of one title: by_title holds whichever came last

    with (args.out / "laws.jsonl").open("w", encoding="utf-8") as fh:
        for l in laws:
            fh.write(json.dumps(l, ensure_ascii=False) + "\n")
    report["laws"] = len(laws)
    report["kinds"] = dict(report["kinds"])
    report["dup_law_ids"] = [k for k, v in Counter(l["law_id"] for l in laws).items() if v > 1]
    report["orphan_subordinates"] = [l["title"] for l in laws if l["parent_title"] and not l["parent_uid"]][:50]
    (args.out / "enumerate_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k in ("files", "laws", "kinds", "empty_articles")}, ensure_ascii=False))
    print(f"order issues in {len(report['order_issues'])} laws, errors {len(report['errors'])}")


if __name__ == "__main__":
    main()
