# SPDX-License-Identifier: Apache-2.0
"""Versions and in-force state from the law.go.kr lists (LAWGO_ANALYSES B1, B2, B5).

eflawList gives every version of every statute (법령ID, MST, dates, 제개정구분, 현행/연혁/시행예정); delHst gives only the
serial number and deletion date of records removed from the database, per kind. Neither names why a record was removed.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.graph import broken as brk
from lawlean.llmops import lawgo, lawgo_net
from lawlean.platform import view

from .common import Board, Cache, MissingData, Result, Scope
from lawlean.corpus.parents import load_laws

REPEAL = ("폐지", "타법폐지", "일괄폐지")          # 폐지제정 is a repeal-and-enact: the law goes on
DEL_KINDS = {"법령": "statute", "행정규칙": "admrule", "자치법규": "ordinance", "학칙공단": "institution_rule"}
RE_DATE = re.compile(r"<?\s*(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})")
RE_REF_KINDS = ("ref", "buchik_ref")


def digits(s) -> str:
    return re.sub(r"\D", "", str(s or ""))[:8]


def eflaw_versions(cache: Cache, board: Board | None = None) -> dict[str, list[dict]]:
    """{law uid: [version rows]} from eflawList, oldest first."""
    out: dict[str, list[dict]] = defaultdict(list)
    for d in cache.list_docs("eflawList", board=board):
        if d.get("법령ID") and d.get("법령일련번호"):
            out[lawgo_net.law_id(d["법령ID"])].append({
                "mst": str(d["법령일련번호"]), "name": str(d.get("법령명한글", "")), "code": str(d.get("현행연혁코드", "")),
                "type": str(d.get("제개정구분명", "")), "effective": digits(d.get("시행일자")),
                "promulgated": digits(d.get("공포일자"))})
    for v in out.values():
        v.sort(key=lambda r: (r["promulgated"], r["effective"], int(r["mst"]) if r["mst"].isdigit() else 0))
    return dict(out)


def deleted_records(cache: Cache) -> dict[str, dict[str, str]]:
    """{kind: {serial: deletion date}} from delHst."""
    out: dict[str, dict[str, str]] = defaultdict(dict)
    for d in cache.list_docs("delHst"):
        if d.get("일련번호") and d.get("삭제일자"):
            out[DEL_KINDS.get(str(d.get("구분명")), str(d.get("구분명")))][str(d["일련번호"])] = digits(d["삭제일자"])
    return dict(out)


def repeal_of(versions: list[dict], date: str) -> tuple[str, dict] | None:
    """("repealed" | "repeal_pending", the repeal version) when the law's last version is a repeal and nothing of it
    is listed as current."""
    if not versions or versions[-1]["type"] not in REPEAL:
        return None
    last = versions[-1]
    if last["effective"] > date:
        return "repeal_pending", last
    return None if any(v["code"] == "현행" for v in versions) else ("repealed", last)


def law_rows(path: Path) -> dict[str, dict]:
    return {x["uid"]: x for x in load_laws(path)}


# ── B1 ───────────────────────────────────────────────────────────────────────────────────────────────

BATCH_CLASSES = {
    "batch_older": ("the batch corpus holds an earlier version than the pin", "배치 말뭉치가 고정 버전보다 이전 버전"),
    "batch_newer": ("the batch corpus holds a later version than the pin", "배치 말뭉치가 고정 버전보다 이후 버전"),
    "same_date_other_mst": ("another MST with the same promulgation date", "공포일은 같고 일련번호만 다른 버전"),
    "not_in_batch_corpus": ("a pinned law the batch corpus does not have", "배치 말뭉치에 없는 고정 법령"),
    "only_in_batch_corpus": ("a batch-corpus law the pin does not have", "고정 말뭉치에 없는 배치 법령"),
}


def batch_corpus(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    if not a.batch_laws.is_file():
        raise MissingData(f"no laws.jsonl of the batch corpus at {a.batch_laws}")
    batch = law_rows(a.batch_laws)
    sent: Counter = Counter()
    if a.batch_plan:
        with a.batch_plan.open(encoding="utf-8") as fh:
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                if len(parts) > 1 and parts[1].startswith("L"):
                    sent[parts[1]] += 1
    scope = Scope(a.laws, {**batch, **pin})
    differ = [u for u in sorted(set(pin) | set(batch)) if scope.ok(u)
              and (u not in pin or u not in batch or str(pin[u]["mst"]) != str(batch[u]["mst"]))]
    board.step("eflawList")
    versions = eflaw_versions(cache, board)
    board.step("delHst")
    gone = deleted_records(cache).get("statute", {})
    board.step("compare", len(differ))
    rows = []
    for i, uid in enumerate(differ):
        p, b = pin.get(uid), batch.get(uid)
        by_mst = {v["mst"]: v for v in versions.get(uid, [])}
        row = {"law": uid, "title": (p or b)["title"]}
        for side, law in (("pin", p), ("batch", b)):
            mst = str(law["mst"]) if law else ""
            v = by_mst.get(mst, {})
            row.update({f"{side}_mst": mst, f"{side}_promulgated": v.get("promulgated") or digits(law and law.get("promulgated")),
                        f"{side}_effective": v.get("effective") or digits(law and law.get("effective")),
                        f"{side}_status": v.get("code", "") if law else "", f"{side}_deleted_on": gone.get(mst, "")})
        if not b:
            row["class"] = "not_in_batch_corpus"
        elif not p:
            row["class"] = "only_in_batch_corpus"
        elif row["batch_promulgated"] == row["pin_promulgated"]:
            row["class"] = "same_date_other_mst"
        else:
            row["class"] = "batch_older" if row["batch_promulgated"] < row["pin_promulgated"] else "batch_newer"
        row["in_eflawlist"] = bool(versions.get(uid))
        if sent:
            row["articles_sent"] = sent.get(uid, 0)
        rows.append(row)
        board.tick(i + 1, len(differ))
        board.peek(rows, dict(Counter(r["class"] for r in rows)))
    c = view.col
    cols = [c("law", "Law", "law_id", "법령"), c("title", "Title", "text", "법령명"), c("class", "Class", "text", "분류"),
            c("pin_mst", "Pinned MST", "text", "고정 일련번호"), c("pin_promulgated", "Pinned promulgation", "text", "고정 공포일"),
            c("batch_mst", "Batch MST", "text", "배치 일련번호"),
            c("batch_promulgated", "Batch promulgation", "text", "배치 공포일"),
            c("batch_status", "Batch status", "text", "배치 현행 구분"), c("pin_status", "Pinned status", "text", "고정 현행 구분")]
    if sent:
        cols.append(c("articles_sent", "Articles sent", "int", "보낸 조문 수"))
    res = Result("official_batch_corpus", "Corpus version of the submitted batches",
                 "제출한 배치가 쓴 말뭉치 버전", BATCH_CLASSES, a, scope)
    res.step("differ", "Laws whose version differs between the two law tables", "두 법령 표에서 버전이 다른 법령",
             [{"law": u} for u in differ], {"laws_differing": len(differ)})
    res.step("lookup", "Look the versions up in eflawList and delHst", "eflawList와 delHst에서 버전 조회", rows)
    res.write(dest, cache, rows, cols,
              {"laws_pinned": len(pin), "laws_batch_corpus": len(batch),
               "other_mst": sum(1 for r in rows if r["pin_mst"] and r["batch_mst"])},
              ["Compare MST per law id between the pinned laws.jsonl and the laws.jsonl of the batch corpus.",
               "Look each MST up in eflawList (dates, 현행/연혁) and delHst (deletion date).",
               "That the submitted batches were built from this batch corpus is an assumption of the input, not a result."],
              {"batch_laws": a.batch_laws.name, "batch_laws_sha256": sha(a.batch_laws)})


def sha(path: Path) -> str:
    from lawlean.llmops import runs
    return runs.sha256(path)


# ── B2 ───────────────────────────────────────────────────────────────────────────────────────────────

GONE_CLASSES = {
    "deleted_record": ("a version of the law is a deleted record (delHst)", "삭제 이력에 있는 법령"),
    "repealed": ("the last version is a repeal in force", "폐지되어 효력을 잃은 법령"),
    "repeal_pending": ("a repeal is promulgated but not yet in force", "폐지가 공포되고 아직 시행 전인 법령"),
    "not_yet_in_force": ("no version in force on the reference date", "기준일에 시행 중인 버전이 없는 법령"),
    "listed_current_elsewhere": ("eflawList marks a version current, lawList lacks the law", "eflawList에는 현행이나 목록에 없는 법령"),
    "history_only": ("only past versions, the last one not a repeal", "연혁만 있고 마지막이 폐지가 아닌 법령"),
    "no_record": ("not in eflawList or delHst", "eflawList와 삭제 이력에 모두 없는 법령"),
}


def gone_laws(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    board.step("lawList")
    listed = {lawgo_net.law_id(d["법령ID"]) for d in cache.list_docs("lawList", board=board) if d.get("법령ID")}
    board.step("eflawList")
    versions = eflaw_versions(cache, board)
    board.step("delHst")
    gone = deleted_records(cache).get("statute", {})
    scope = Scope(a.laws, pin)
    missing = sorted(u for u in set(pin) - listed if scope.ok(u))
    board.step("classify", len(missing))
    rows = []
    for i, uid in enumerate(missing):
        law, vs = pin[uid], versions.get(uid, [])
        msts = {str(law["mst"]), *(v["mst"] for v in vs)}
        deleted = sorted(gone[m] for m in msts if m in gone)
        repeal = repeal_of(vs, a.date)
        if deleted and not repeal:
            cls = "deleted_record"
        elif repeal:
            cls = repeal[0]
        elif vs and all(v["effective"] > a.date for v in vs) or not vs and digits(law.get("effective")) > a.date:
            cls = "not_yet_in_force"
        elif any(v["code"] == "현행" for v in vs):
            cls = "listed_current_elsewhere"
        elif vs:
            cls = "history_only"
        else:
            cls = "no_record"
        last = repeal[1] if repeal else (vs[-1] if vs else {})
        rows.append({"law": uid, "title": law["title"], "kind": law.get("kind", ""), "class": cls,
                     "pin_mst": str(law["mst"]), "pin_effective": digits(law.get("effective")),
                     "last_type": last.get("type", ""), "last_effective": last.get("effective", ""),
                     "deleted_on": deleted[-1] if deleted else "", "versions": len(vs)})
        board.tick(i + 1, len(missing))
        board.peek(rows, dict(Counter(r["class"] for r in rows)))
    c = view.col
    res = Result("official_repealed", "Pinned laws missing from the current law list", "현행 법령 목록에 없는 고정 법령",
                 GONE_CLASSES, a, scope)
    res.step("missing", "Pinned laws whose law id is not in lawList", "lawList에 법령ID가 없는 고정 법령",
             [{"law": u, "title": pin[u]["title"]} for u in missing], {"pinned": len(pin), "listed": len(listed),
                                                                       "missing": len(missing)})
    res.step("classify", "Classify by eflawList and delHst", "eflawList와 delHst로 분류", rows)
    res.write(dest, cache, rows,
              [c("law", "Law", "law_id", "법령"), c("title", "Title", "text", "법령명"), c("kind", "Kind", "text", "종류"),
               c("class", "Class", "text", "분류"), c("last_type", "Last change", "text", "마지막 제개정"),
               c("last_effective", "Effective", "text", "시행일"), c("deleted_on", "Deleted", "text", "삭제일")],
              {"pinned": len(pin), "listed": len(listed), "missing": len(missing)},
              [f"Laws of the pinned laws.jsonl whose 법령ID is not in lawList; reference date {a.date}.",
               "delHst lists serial numbers only: a law is matched by any MST eflawList gives for its 법령ID.",
               "A repeal is the last version's 제개정구분 폐지, 타법폐지 or 일괄폐지."],
              {"date": a.date})


# ── B5 ───────────────────────────────────────────────────────────────────────────────────────────────

REF_CLASSES = {
    "valid_when_written": ("the citing text was last changed before the target went away",
                           "대상이 사라지기 전에 마지막으로 고친 인용 문구"),
    "amended_since": ("the citing unit was amended on or after that date and still cites it",
                      "그 날짜 이후에 고쳤는데도 인용이 남은 단위"),
    "order_unknown": ("the dates do not settle the order", "날짜만으로 선후를 정할 수 없음"),
}


def tag_dates(texts) -> list[str]:
    return [f"{y}{int(m):02d}{int(d):02d}" for t in texts for y, m, d in RE_DATE.findall(t)]


def read_units(path: Path, needed: set[str]) -> dict[str, dict]:
    """The units in `needed` and their ancestors (uid -> unit)."""
    want = set(needed)
    for u in list(needed):
        parts = u.split(".")
        want.update(".".join(parts[:n]) for n in range(2, len(parts)))
    return {u["uid"]: u for u in lawgo.jsonl(path) if u["uid"] in want}


def amended_on(units: dict, uid: str) -> str:
    """The latest date in the amendment tags of the unit and its ancestors ("" when none)."""
    parts = uid.split(".")
    found = [d for n in range(2, len(parts) + 1) for d in tag_dates((units.get(".".join(parts[:n])) or {}).get("tags") or [])]
    return max(found, default="")


def order(units: dict, src: str, law: dict, gone_on: str) -> str:
    promulgated = digits(law.get("promulgated"))
    if promulgated and promulgated < gone_on:
        return "valid_when_written"                        # the law's whole text is older than the target's end
    last = amended_on(units, src)
    if not last or not gone_on:
        return "order_unknown"
    return "amended_since" if last >= gone_on else "valid_when_written"


def delegated_serials(cache: Cache, board: Board, deleted: dict, scope: Scope | None = None):
    """Delegation links of lsDelegated that point at a record delHst lists."""
    kinds = {"law": "statute", "admrule": "admrule", "ordinance": "ordinance", "rule": "institution_rule"}
    for uid, docs in cache.law_docs("lsDelegated", board):
        if scope and not scope.ok(uid):
            continue
        for link in (x for d in docs for x in lawgo.delegated_links(d)):
            when = deleted.get(kinds.get(link["kind"], ""), {}).get(link["serial"])
            if when:
                src = lawgo_net.unit_id(uid, link["position"]) or f"{uid}.A{link['article']}"
                yield uid, src, kinds[link["kind"]], link, when


def deleted_refs(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("eflawList")
    versions = eflaw_versions(cache, board)
    board.step("delHst")
    deleted = deleted_records(cache)
    repealed, pending = {}, 0
    for uid, vs in versions.items():
        r = repeal_of(vs, a.date)
        if r and r[0] == "repealed":
            repealed[uid] = r[1]
        pending += bool(r and r[0] == "repeal_pending")

    board.step("units")
    dead: dict[str, str] = {}                                        # deleted unit -> its deletion date in the text
    for u in lawgo.jsonl(a.units / "units.jsonl"):
        if u.get("deleted"):
            dates = tag_dates([u.get("text") or "", *(u.get("tags") or [])])
            dead[u["uid"]] = max(dates, default="")
    board.step("edges")
    hits = []
    for e in lawgo.jsonl(a.graph / "edges.jsonl"):
        if e.get("kind") not in RE_REF_KINDS or not e.get("dst"):
            continue
        src_law, dst_law = e["src"].split(".")[0], e["dst"].split(".")[0]
        if not scope.ok(src_law):
            continue
        if dst_law != src_law and dst_law in repealed and src_law not in repealed:
            hits.append((e, "repealed_law", dst_law, repealed[dst_law]["effective"], "eflawList"))
        elif brk.is_broken(e, set(dead)) == "삭제된 조문":
            unit = e["dst"] if e["dst"] in dead else ".".join(e["dst"].split(".")[:2])
            hits.append((e, "deleted_article", dst_law, dead.get(unit, ""), "pinned text"))
    board.step("lsDelegated")
    delegated = list(delegated_serials(cache, board, deleted, scope))
    # law.go.kr also drops superseded records of an instrument that is still current: not a dead reference
    current = {("statute", lawgo.norm_title(v["name"])) for vs in versions.values() for v in vs if v["code"] != "연혁"}
    if cache.files("admrulList", "all*.json"):
        current |= {("admrule", lawgo.norm_title(str(d.get("행정규칙명", "")))) for d in cache.list_docs("admrulList")
                    if d.get("현행연혁구분") == "현행"}
    superseded = [d for d in delegated if (d[2], lawgo.norm_title(d[3]["title"])) in current]
    delegated = [d for d in delegated if (d[2], lawgo.norm_title(d[3]["title"])) not in current]
    board.step("dates", len(hits) + len(delegated))
    units = read_units(a.units / "units.jsonl", {h[0]["src"] for h in hits} | {d[1] for d in delegated})
    broken_csv = a.graph / "analysis" / "broken_refs.csv"
    grades = {}
    if broken_csv.is_file():
        import csv
        with broken_csv.open(encoding="utf-8", newline="") as fh:
            grades = {(r["src"], r["target"]): r.get("grade", "") for r in csv.DictReader(fh)}

    rows = []

    def add(src: str, law_uid: str, target: str, target_name: str, what: str, surface: str, when: str, source: str,
            grade: str = "") -> None:
        law = pin.get(law_uid, {})
        rows.append({"uid": src, "law_title": law.get("title", ""), "target_kind": what, "target": target,
                     "target_title": target_name, "surface": surface, "gone_on": when, "date_from": source,
                     "law_promulgated": digits(law.get("promulgated")), "unit_amended": amended_on(units, src),
                     "class": order(units, src, law, when) if when else "order_unknown",
                     **({"broken_grade": grade} if grade else {})})

    seen_kinds: Counter = Counter()
    for i, (e, what, dst_law, when, source) in enumerate(hits):
        name = pin[dst_law]["title"] if dst_law in pin else (versions.get(dst_law) or [{}])[-1].get("name", "")
        add(e["src"], e["src"].split(".")[0], e.get("dst_missing") or e["dst"], name, what, e.get("surface", ""), when,
            source, grades.get((e["src"], e.get("dst_missing") or e["dst"]), ""))
        board.tick(i + 1, len(hits) + len(delegated))
        seen_kinds[what] += 1
        board.peek(rows, dict(seen_kinds))
    for uid, src, kind, link, when in delegated:
        add(src, uid, f"{kind}:{link['serial']}", link["title"], "deleted_record", link["link"], when, "delHst")

    board.step("names")
    names = unresolved_repealed(a.graph / "unresolved_names.json", versions, repealed)
    rows.sort(key=lambda r: (r["target_kind"], r["uid"], r["target"]))
    kinds = Counter(r["target_kind"] for r in rows)
    c = view.col
    res = Result("official_deleted_refs", "References to repealed or deleted instruments", "폐지·삭제된 대상에 대한 인용",
                 REF_CLASSES, a, scope)
    res.step("repealed", "Statutes whose last version is a repeal in force", "폐지가 시행된 법률과 명령",
             [{"law": u, "name": v["name"], "repealed_on": v["effective"], "type": v["type"]}
              for u, v in sorted(repealed.items())], {"repealed": len(repealed), "repeal_pending": pending})
    res.step("articles", "Deleted units of the pinned text and their dates", "고정 본문의 삭제 단위와 삭제일",
             [{"uid": k, "deleted_on": v} for k, v in sorted(dead.items())],
             {"deleted_units": len(dead), "with_date": sum(map(bool, dead.values()))})
    res.step("superseded", "Removed records whose instrument is still current (left out of the rows)",
             "삭제된 기록이지만 같은 이름의 현행 규정이 있어 행에서 뺀 연결",
             [{"uid": d[1], "kind": d[2], "serial": d[3]["serial"], "title": d[3]["title"], "deleted_on": d[4]}
              for d in superseded])
    res.step("join", "References that point at them, dated", "그 대상을 가리키는 인용과 날짜", rows)
    res.step("names", "Unresolved names that are titles of repealed statutes", "폐지 법령 제목과 같은 미해결 이름", names)
    res.write(dest, cache, rows,
              [c("uid", "Citing unit", "unit_id", "인용 단위"), c("law_title", "Law", "text", "법령명"),
               c("target_kind", "Target kind", "text", "대상 종류"), c("target_title", "Target", "text", "대상"),
               c("surface", "Wording", "text", "인용 문구"), c("gone_on", "Gone on", "text", "폐지·삭제일"),
               c("class", "Class", "text", "분류")],
              {**{f"kind.{k}": n for k, n in kinds.items()}, "repealed_names_unresolved": len(names),
               "repealed_name_citations": sum(n["citations"] for n in names),
               "without_date": sum(not r["gone_on"] for r in rows), "superseded_records_left_out": len(superseded)},
              ["Targets: statutes whose last eflawList version is a repeal in force; deleted units of the pinned text;",
               "  delegation links of lsDelegated whose serial number is in delHst, unless a statute or admin rule of",
               "  the same title is current (then only an old record was removed). Ordinance titles are not checked.",
               "Dates: repeal version's 시행일자; the 삭제 <date> of the unit; delHst 삭제일자.",
               "Order: the citing law's promulgation date, else the latest amendment tag of the citing unit and its parents.",
               "A tag-less unit of a later-promulgated law is order_unknown.",
               "Article-level history is not collected (eflawHist): deletion dates of moved or renumbered units are not known.",
               "delHst has no names: a rule or ordinance cited by name only cannot be matched."],
              {"date": a.date})


def unresolved_repealed(path: Path, versions: dict, repealed: dict) -> list[dict]:
    """Unresolved names of the graph build that are a title of a repealed statute and of no other statute."""
    if not path.is_file():
        return []
    live = {lawgo.norm_title(v["name"]) for uid, vs in versions.items() if uid not in repealed for v in vs}
    gone: dict[str, tuple[str, dict]] = {}
    for uid, v in repealed.items():
        for x in versions[uid]:
            gone[lawgo.norm_title(x["name"])] = (uid, v)
    out = []
    for name, n in json.loads(path.read_text(encoding="utf-8")):
        key = lawgo.norm_title(name)
        if key in gone and key not in live:
            uid, v = gone[key]
            out.append({"name": name, "citations": n, "law": uid, "repealed_on": v["effective"]})
    return out
