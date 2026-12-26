# SPDX-License-Identifier: Apache-2.0
"""The analyses behind the stages annex_text, annex_tables and annex_check (lawlean/annex/registry.py)."""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lawlean.llmops import lawgo
from lawlean.official_net.article_dates import C, Scope, emit
from lawlean.official_net.common import Board, Cache, MissingData, Result
from lawlean.platform import atomicio

from . import pinned, tables, text

TEXT_FILE, TABLES_FILE = "annexes.jsonl", "annex_tables.jsonl"
CLASSES = {"ok": ("text read", "본문을 읽음"), "deleted": ("the pinned annex is deleted or moved away", "삭제 또는 이동된 별표"),
           "file_missing": ("no collected file", "파일 없음"),
           "title_mismatch": ("the official list has another annex under this number", "같은 번호에 다른 별표가 있음"),
           "unreadable": ("format not read or broken file", "읽지 못한 파일"),
           "image_only": ("pictures and no text", "그림뿐임"), "object_only": ("equation or OLE objects and no text", "수식·개체뿐임"),
           "empty": ("neither text nor objects", "본문도 개체도 없음"), "error": ("reading failed", "읽는 중 오류")}
TABLE_CLASSES = {"typed": ("at least one typed value cell", "값 칸이 하나 이상 타입됨"),
                 "conditions_only": ("typed ranges in key or header cells, no typed value cell", "조건 범위만 타입됨"),
                 "untyped": ("tables, nothing typed", "표는 있으나 타입된 칸 없음"), "no_table": ("no table part", "표 없음"),
                 "not_read": ("no text of the annex", "본문이 없는 별표"), "error": ("typing failed", "타입 붙이는 중 오류")}
CALC = re.compile("과태료|과징금|행정처분|처분\\s?기준|수수료|사용료|점용료|요금|요율|세율|비율|금액|보상|급여|수당|연금|지급|가산|감경|점수|배점|부담금|기준")


def commit_of(repo: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def unused(dest: Path, name: str) -> None:
    """Refuse a result directory that already holds this stage's output: an earlier output is never overwritten."""
    if (Path(dest) / name).exists():
        raise MissingData(f"{name} is already in {dest}; give an empty --dest")


# ---- annex_text -----------------------------------------------------------------------------------------------
_CTX: dict = {}


def _init(index: dict, files: str) -> None:
    _CTX.update(index=index, files=Path(files))


def _one(annex: pinned.Annex) -> dict:
    try:
        return text.read_annex(annex, _CTX["index"], _CTX["files"])
    except Exception as e:      # noqa: BLE001  (one bad annex must not stop the run)
        return dict(text.blank_row(annex), status="error", why=f"{type(e).__name__}: {e}"[:200])


RE_OTHER = re.compile(r"(?:「(?P<title>[^」]{1,80})」|(?<![가-힣])(?P<pre>법|영|규칙|시행령|시행규칙))\s*$")


# "별표와 같다": a law with one annex does not number it
RE_UNNUMBERED = re.compile(r"(?<![가-힣])(?<!별지 )별표(?=\s*(?:와|과|에\s*따|의\s|를|에서|에\s|[.)]|$))")


def names_the_only_annex(body: str) -> bool:
    """Whether the text names "별표" with no number and no other law in front of it."""
    return any(not RE_OTHER.search(body[:m.start()]) for m in RE_UNNUMBERED.finditer(body))


def linked(a, annexes: dict[str, str], board: Board) -> tuple[dict[str, list[str]], Counter]:
    """annex id -> citing unit uids. The graph files an annex mention under the citing law; a mention written with
    「another law」, 법 or 영 in front of it is moved to that law, or dropped when it cannot be named."""
    stats: Counter = Counter()
    graph = Path(a.graph) / "edges.jsonl" if a.graph else None
    if not graph or not graph.is_file():
        return {}, stats
    edges = []
    with graph.open(encoding="utf-8") as fh:
        for line in fh:
            if '"attachment"' in line:
                e = json.loads(line)
                if e.get("kind") == "attachment" and text.RE_SURFACE.match(e.get("surface", "")):
                    edges.append(e)
    units = Path(a.units) / "units.jsonl"
    wanted = {e["src"] for e in edges}
    bodies: dict[str, str] = {}
    held = Counter(annexes.values())
    solo = {uid: aid for aid, uid in annexes.items() if held[uid] == 1 and aid.endswith(".T0")}
    unnumbered: dict[str, set[str]] = {}
    if units.is_file():
        with units.open(encoding="utf-8") as fh:
            for line in fh:
                u = json.loads(line)
                if u.get("uid") in wanted:
                    bodies[u["uid"]] = u.get("text") or ""
                aid = solo.get(str(u.get("uid")).split(".")[0])
                if aid and names_the_only_annex(u.get("text") or ""):
                    unnumbered.setdefault(aid, set()).add(u["uid"])
    laws = lawgo.laws_of(a.units) if (Path(a.units) / "laws.jsonl").is_file() else {}
    by_title = {pinned.norm(d.get("title", "")): u for u, d in laws.items()}
    moved = []
    for e in edges:
        body = bodies.get(e["src"], "")
        targets = set()
        for m in re.finditer(re.escape(e["surface"]) + r"(?![\d]|의\d)", body):
            other = RE_OTHER.search(body[:m.start()])
            if not other:
                targets.add(e["dst_law"])
                continue
            if other["title"]:
                law = by_title.get(pinned.norm(other["title"]))
            else:
                level = "법률" if other["pre"] == "법" else "대통령령" if other["pre"] in ("영", "시행령") else None
                law, seen = e["dst_law"], set()
                while law and law not in seen and not (level and laws.get(law, {}).get("kind") == level):
                    seen.add(law)
                    law = laws.get(law, {}).get("parent_uid")
                if level is None:
                    law = None
            if law:
                targets.add(law)
                stats["links.other_law"] += law != e["dst_law"]
            else:
                stats["links.other_law_unnamed"] += 1
        for law in targets if body else {e["dst_law"]}:
            moved.append(dict(e, dst_law=law))
    stats["links.edges"] = len(edges)
    out = text.references(moved, set(annexes))
    for aid, srcs in unnumbered.items():
        stats["links.unnumbered"] += len(srcs - set(out.get(aid, [])))
        out[aid] = sorted(srcs | set(out.get(aid, [])))
    return out, stats


def annex_text(a, cache: Cache, board: Board, dest: Path) -> None:
    unused(dest, TEXT_FILE)
    scope = Scope(a.laws)
    corpus = Path(a.corpus)
    if not (corpus / "kr").is_dir():
        raise MissingData(f"no pinned corpus at {corpus}")
    files = Path(a.files) if a.files else cache.root / "files"
    if not files.is_dir():
        raise MissingData(f"no annex files directory at {files}")
    board.step("pinned annexes")
    annexes = [x for x in pinned.pinned_annexes(corpus) if scope.has(x.uid, x.uid[1:], x.law)]
    board.step("licbyl")
    index = pinned.licbyl_index(cache.root)
    if not index:
        raise MissingData(f"no licbyl answers in {cache.root}")
    for path in sorted((cache.root / "licbyl").rglob("*.json")):
        cache.load(path)                                            # recorded in snapshot.jsonl
    board.step("links")
    refs, stats = linked(a, {x.id: x.uid for x in annexes}, board)
    units = Path(a.units) / "units.jsonl"
    a.extra_inputs = [units.as_posix()] if units.is_file() else []
    rows: list[dict] = []
    board.step("annex files", len(annexes))

    def results():
        if a.workers > 1:
            with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(index, str(files))) as ex:
                yield from ex.map(_one, annexes, chunksize=16)
        else:
            _init(index, str(files))
            yield from map(_one, annexes)

    def records():
        for i, r in enumerate(results()):
            r["referred_by"] = refs.get(r["id"], [])
            row = {k: v for k, v in r.items() if k not in ("blocks", "objects", "belongs_to", "referred_by")}
            row.update({"class": r["status"], "tables": sum(b["t"] == "tbl" for b in r["blocks"]),
                        "objects": ", ".join(f"{k} {n}" for k, n in sorted(r["objects"].items())),
                        "referred_by": len(r["referred_by"])})
            rows.append(row)
            stats[f"match.{r['match_method']}"] += r["match_method"] is not None
            stats[f"title.{r['title_match']}"] += r["title_match"] is not None
            stats[f"format.{r['format']}"] += r["format"] is not None
            stats[f"title_in_file.{r['title_in_file']}"] += r["status"] == "ok"
            for k in r["objects"]:
                stats[f"annexes_with.{k}"] += 1
            stats["annexes_with.text_drawn_table"] += r["text_drawn_table"]
            stats["annexes_with.belongs_to"] += r["belongs_to"] is not None
            stats["annexes_with.referred_by"] += bool(r["referred_by"])
            board.tick(i + 1, len(annexes))
            yield r

    Path(dest).mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(Path(dest) / TEXT_FILE, records())
    stats["annexes"] = len(rows)
    res = Result("annex_text", "Annex text of the pinned corpus", "고정 말뭉치의 별표 본문", CLASSES, a, scope)
    res.step("read", "Match each pinned annex to its file and read paragraphs and tables", "별표와 파일 대응, 문단·표 읽기", [],
             dict(Counter(r["status"] for r in rows)))
    emit(res, a, dest, cache, rows,
         [C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"), C("class", "Status", "text", "상태"),
          C("match_method", "Match", "text", "대응"), C("tables", "Tables", "int", "표")],
         {k: v for k, v in sorted(stats.items()) if v},
         [f"Annexes: the 별표 entries of the front matter of every statute file of the pinned corpus ({commit_of(corpus)}).",
          "File: the licbyl row with the same (법령MST, 별표번호, 가지번호), used only when the titles agree (punctuation,",
          "  the cited-article tail and amendment notes aside); else the file annex_fetch took from the pinned link.",
          "Readers: hwpx and HWP 5 paragraphs and tables with merged cells; equations, pictures and OLE objects are marked",
          "  in the text and counted, not interpreted. PDF and HWP 3 are not read.",
          "referred_by: units whose text names the annex (stage 02 attachment edges).",
          f"{TEXT_FILE} holds one record per pinned annex with its blocks; rows.jsonl the same without blocks."],
         {"corpus_commit": commit_of(corpus)}, scope=scope)


# ---- annex_tables ---------------------------------------------------------------------------------------------
def read_records(path: Path):
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def locate_input(a, name: str, given) -> Path:
    p = Path(given) if given else Path(a.units) / name
    if p.is_dir():
        p = p / name
    if not p.is_file():
        p2 = Path(a.runs) / str(given) / name
        if not p2.is_file():
            raise MissingData(f"no {name} at {p}")
        p = p2
    return p


def annex_tables(a, cache: Cache, board: Board, dest: Path) -> None:
    unused(dest, TABLES_FILE)
    scope = Scope(a.laws)
    source = locate_input(a, TEXT_FILE, a.text)
    a.extra_inputs = [Path(source).as_posix()]
    rows: list[dict] = []
    stats: Counter = Counter()
    board.step("annexes")

    def records():
        for i, r in enumerate(read_records(source)):
            if not scope.has(r["law_uid"], r["law_uid"][1:], r["law"]):
                continue
            none = {"tables": [], "general_rules": [], "notes": []}
            why = r.get("why", "") if r["status"] == "error" else ""
            try:
                typed = tables.type_annex(r["blocks"]) if r["status"] == "ok" else none
                tables.type_bare_cancels(typed, r.get("title", ""))
                s = tables.summary_of(typed)
                cls = "not_read" if r["status"] != "ok" else "no_table" if not s["tables"] else \
                    "typed" if s["typed_value_cells"] else "conditions_only" if s["range_cells"] else "untyped"
            except Exception as e:      # noqa: BLE001  (one bad annex must not stop the run)
                typed, s, cls, why = none, tables.summary_of(none), "error", f"{type(e).__name__}: {e}"[:200]
            stats["annexes.error"] += cls == "error" or r["status"] == "error"
            if r["status"] != "deleted":
                calc = bool(CALC.search(r["title"]))
                stats["annexes"] += 1
                stats["annexes.calc_titled"] += calc
                stats["annexes.calc_titled.typed"] += calc and cls == "typed"
                stats["annexes.typed"] += cls == "typed"
            stats.update({k: v for k, v in s.items()})
            for t in typed["tables"]:
                for c in t["cells"]:
                    if c["value"]:
                        stats[f"values.{c['value']['type']}"] += 1
            rows.append({"class": cls, "id": r["id"], "law": r["law"], "title": r["title"], "status": r["status"], **s,
                         "general_rules": len(typed["general_rules"]), "notes": len(typed["notes"]), "why": why})
            board.tick(i + 1)
            if r["status"] == "ok":
                yield {**{k: r[k] for k in ("id", "law_uid", "law", "level", "mst", "title", "belongs_to", "referred_by",
                                            "source_file", "sha256", "match_method", "objects")}, "class": cls, **typed,
                       **({"why": why} if why else {})}

    Path(dest).mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(Path(dest) / TABLES_FILE, records())
    res = Result("annex_tables", "Typed annex tables", "타입을 붙인 별표의 표", TABLE_CLASSES, a, scope)
    res.step("type", "Cut tables at spanning rows; header rows, key columns, exact values, ranges, rules", "표 나누기와 값 타입", [],
             dict(Counter(r["class"] for r in rows)))
    emit(res, a, dest, cache, rows,
         [C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"), C("class", "Class", "text", "분류"),
          C("value_cells", "Value cells", "int", "값 칸"), C("typed_value_cells", "Typed", "int", "타입됨")],
         {k: v for k, v in sorted(stats.items()) if v},
         ["A cell is typed only when its whole text is one value: money in won, rate (%, ‰, ratio), duration, quantity, bare",
          "  number, range with open or closed ends (이상/초과/이하/미만/이내; '~' leaves it unsaid), sanction or suspension.",
          "A unit declared by a header ('금액(만원)') or a caption ('단위: 만원') applies to bare numbers; unit_from says which.",
          "Every typed cell keeps its literal text and position (block, row, column). Anything else stays untyped.",
          "일반기준 and 비고 text is attached to the annex with the rules it names (가중, 감경, 합산, 끝수); it is not computed.",
          "A typed value is a reading to verify against the source, not a legal conclusion."],
         {"input": Path(source).as_posix()}, scope=scope)
