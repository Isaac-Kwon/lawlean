# SPDX-License-Identifier: Apache-2.0
"""view.json (lawlean.view/v1): how a stage describes its steps, outputs and how to look at the result.

Contract: docs/contracts/view.md, schema: schemas/view.v1.json. This module is the one place that writes, reads and
checks it (standard library only), so a stage adopts it in a few lines:

    from lawlean.platform import view
    view.auto(out_dir, "survey_network", "Law network", counts=counts, descriptions=desc, precision=prec,
              labels=["review_candidates"])          # one step, one output per result file, a counts view, a table view per table

or builds it by hand:

    v = view.View("my_stage", "My stage")
    v.step("read", "Read the graph", counts={"laws": 1200})
    v.output("rows", "rows.csv", kind="table", rows=40, step="read")
    v.table("rows", "Rows", source="rows", columns=[view.col("uid", "Article", "unit_id")])
    v.write(out_dir)

A run without view.json keeps working everywhere; readers call `find` and `load` and treat None as "no view".
view.json 은 단계, 중간 산출물, 결과를 보는 방법을 적은 파일이다.
"""
from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

SCHEMA = "lawlean.view/v1"
FILE = "view.json"
PREVIEW_ROWS = 20            # rows copied inline into a table view
COUNT_LIMIT = 64_000_000     # row counts are read only from files up to this size
SEARCH = (FILE, "tool/" + FILE, "lawmap/" + FILE)

COL_TYPES = ("text", "int", "number", "percent", "date", "bool", "unit_id", "law_id", "run_id")
OUTPUT_KINDS = ("table", "json", "markdown", "text", "file", "directory")
VIEW_KINDS = ("table", "counts", "chart", "precision", "text")
CHARTS = ("bar", "hbar", "line", "histogram", "scatter", "heatmap", "pie", "network", "treemap")
STEP_STATUS = ("done", "skipped", "failed", "pending")
LABEL_KINDS = ("review_candidates", "practice_unverified", "provisional", "rule_based", "info")
LABELS = {   # standard labels: id -> (kind, English text, Korean text)
    "review_candidates": ("review_candidates", "review candidates, not errors",
                          "검토 후보이며 오류로 단정하지 않는다"),
    "practice_unverified": ("practice_unverified", "practice (unverified)", "실무례(미검증)"),
    "provisional": ("provisional", "provisional", "잠정"),
    "rule_based": ("rule_based", "rule-based, no model", "규칙 기반(모델 미사용)"),
}
UNIT_ID = re.compile(r"^L[0-9A-Za-z]+(\.A\d+(_\d+)?(\.P\d+(\.I\d+(\.S\d+)?)?)?)?$")
ID = re.compile(r"^[a-z][a-z0-9_]*$")
UNIT_COLS = {"uid", "unit", "unit_id", "article", "article_uid", "src", "dst", "target", "key"}
LAW_COLS = {"law", "law_id", "law_uid", "src_law", "dst_law"}


def col(key: str, title: str, type: str = "text", title_ko: str = "", **extra) -> dict:
    """A table column: `key` in the rows, shown as `title`; `type` says how to format and whether it links."""
    return {"key": key, "title": title, **({"title_ko": title_ko} if title_ko else {}), "type": type, **extra}


class View:
    def __init__(self, stage: str, title: str, title_ko: str = "", run_id: str | None = None, summary: str = "",
                 labels: list[str] | None = None) -> None:
        self.doc: dict = {"schema": SCHEMA, "stage": stage, "title": title, "steps": [], "outputs": [], "views": [],
                          "labels": []}
        if title_ko:
            self.doc["title_ko"] = title_ko
        if run_id:
            self.doc["run_id"] = run_id
        if summary:
            self.doc["summary"] = summary
        for k in labels or []:
            self.label(k)

    # ---- parts
    def label(self, id: str, text: str = "", text_ko: str = "", kind: str | None = None) -> str:
        std = LABELS.get(id)
        if any(x["id"] == id for x in self.doc["labels"]):
            return id
        self.doc["labels"].append({"id": id, "kind": kind or (std[0] if std else "info"),
                                   "text": text or (std[1] if std else id), "text_ko": text_ko or (std[2] if std else "")})
        return id

    def step(self, id: str, title: str, status: str = "done", counts: dict | None = None, note: str = "",
             title_ko: str = "", outputs: list[str] | None = None) -> dict:
        s = {"id": id, "title": title, "status": status, **({"title_ko": title_ko} if title_ko else {}),
             **({"counts": counts} if counts else {}), **({"note": note} if note else {}),
             **({"outputs": outputs} if outputs else {})}
        self.doc["steps"].append(s)
        return s

    def output(self, id: str, path: str, kind: str = "file", rows: int | None = None, bytes: int | None = None,
               step: str | None = None, title: str = "", intermediate: bool = False, held: bool = False,
               held_reason: str = "", held_reason_ko: str = "") -> dict:
        """`held`: the data is held back (not to be published or shown as a result); see `hold`."""
        o = {"id": id, "path": path, "kind": kind, **({"rows": rows} if rows is not None else {}),
             **({"bytes": bytes} if bytes is not None else {}), **({"step": step} if step else {}),
             **({"title": title} if title else {}), **({"intermediate": True} if intermediate else {})}
        self.doc["outputs"].append(o)
        if held or held_reason:
            self.hold(id, held_reason, held_reason_ko)
        return o

    def hold(self, id: str, reason: str = "", reason_ko: str = "") -> None:
        """Mark an output or a view (by id) as held: `held: true` with an optional reason in English and Korean. An
        exporter must not publish held data and a viewer must not show it as a result (docs/contracts/view.md §3)."""
        for item in (*self.doc["outputs"], *self.doc["views"]):
            if item["id"] == id:
                item.update({"held": True, **({"held_reason": reason} if reason else {}),
                             **({"held_reason_ko": reason_ko} if reason_ko else {})})
                return
        raise KeyError(f"no output or view {id!r} to hold")

    def _view(self, kind: str, id: str, title: str, labels: list[str] | None, title_ko: str, **body) -> dict:
        v = {"id": id, "kind": kind, "title": title, **({"title_ko": title_ko} if title_ko else {}),
             **({"labels": [self.label(x) for x in labels]} if labels else {}), **body}
        self.doc["views"].append(v)
        return v

    def table(self, id: str, title: str, source: str, columns: list[dict], rows: list[dict] | None = None,
              total: int | None = None, sort: str | None = None, labels: list[str] | None = None, title_ko: str = "") -> dict:
        """`source` is the id of an output holding every row; `rows` an inline preview (at most PREVIEW_ROWS)."""
        return self._view("table", id, title, labels, title_ko, source=source, columns=columns,
                          **({"rows": rows[:PREVIEW_ROWS]} if rows else {}), **({"total": total} if total is not None else {}),
                          **({"sort": sort} if sort else {}))

    def counts(self, id: str, title: str, items: dict, descriptions: dict | None = None, labels: list[str] | None = None,
               title_ko: str = "", titles_ko: dict | None = None) -> dict:
        """`items` {name: number}; a nested {"in_force": n, "later": m} dict becomes a group of the same name.
        `titles_ko` {name or "group.name": Korean title} gives an item its `title_ko`."""
        out = []
        for k, val in items.items():
            if isinstance(val, dict):
                out += [{"key": f"{k}.{k2}", "title": f"{k} / {k2}", "value": v2, "group": k,
                         **({"title_ko": titles_ko[f"{k}.{k2}"]} if f"{k}.{k2}" in (titles_ko or {}) else {})}
                        for k2, v2 in val.items() if isinstance(v2, (int, float)) and not isinstance(v2, bool)]
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                d = (descriptions or {}).get(k)
                out.append({"key": k, "title": k, "value": val, **({"description": d} if isinstance(d, str) and d else {}),
                            **({"title_ko": titles_ko[k]} if k in (titles_ko or {}) else {})})
        return self._view("counts", id, title, labels, title_ko, items=out)

    def chart(self, id: str, title: str, chart: str, series: list[dict] | None = None, source: str | None = None,
              x: str | None = None, y: str | None = None, labels: list[str] | None = None, title_ko: str = "") -> dict:
        """`series` [{name, points: [[x, y], ...]}] inline, or `source` (an output id) with the `x`/`y` columns."""
        body = {"chart": chart, **({"series": series} if series else {}), **({"source": source} if source else {}),
                **({"x": x} if x else {}), **({"y": y} if y else {})}
        return self._view("chart", id, title, labels, title_ko, **body)

    def precision(self, id: str, title: str, record: dict, labels: list[str] | None = None, title_ko: str = "") -> dict:
        """`record` is the precision record of the hand-judged sample (survey/common.precision)."""
        keys = ("sample_n", "correct", "partly", "wrong", "judged_by", "date", "by_group")
        return self._view("precision", id, title, labels, title_ko, **{k: record[k] for k in keys if k in record})

    def text(self, id: str, title: str, markdown: str, labels: list[str] | None = None, title_ko: str = "") -> dict:
        return self._view("text", id, title, labels, title_ko, markdown=markdown)

    # ---- result
    def validate(self) -> list[str]:
        return validate(self.doc)

    def write(self, directory: Path, name: str = FILE) -> Path:
        """Check and write `directory/view.json`; a document that breaks the contract raises ValueError."""
        problems = self.validate()
        if problems:
            raise ValueError("view.json breaks lawlean.view/v1: " + "; ".join(problems[:5]))
        path = Path(directory) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(self.doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, path)
        return path


# ---------------------------------------------------------------------------------------------- reading


def find(run_dir: Path) -> Path | None:
    """The view.json of a run directory (run root, else `tool/`, else `lawmap/`), or None."""
    for rel in SEARCH:
        p = Path(run_dir) / rel
        if p.is_file():
            return p
    return None


def load(run_dir: Path) -> dict | None:
    """The view of a run as a dict, or None when it has none or the file is not a valid lawlean.view/v1."""
    p = find(run_dir)
    if p is None:
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and not validate(doc) else None


def held_ids(doc: dict) -> dict[str, list[str]]:
    """Ids of the held outputs and views of a document: {"outputs": [...], "views": [...]}. An exporter skips the held
    outputs (and the files they name) and a viewer does not show the held views as results."""
    return {k: [x["id"] for x in doc.get(k, []) if x.get("held") is True] for k in ("outputs", "views")}


def read_rows(directory: Path, output: dict, limit: int = 200, offset: int = 0) -> list[dict]:
    """Rows of a table output (csv, tsv or jsonl) as dicts. The path is relative to the directory of view.json."""
    return list(_iter_rows(Path(directory) / output["path"], offset + limit))[offset:]


# ---------------------------------------------------------------------------------------------- check


def validate(doc) -> list[str]:
    """Problems of a view document against lawlean.view/v1 (empty when it is valid). Mirrors schemas/view.v1.json."""
    bad: list[str] = []
    if not isinstance(doc, dict):
        return ["the document must be an object"]

    def need(d: dict, key: str, kind, where: str) -> bool:
        if not isinstance(d.get(key), kind) or (kind is str and not d[key]):
            bad.append(f"{where}.{key} missing or of the wrong type")
            return False
        return True

    if doc.get("schema") != SCHEMA:
        bad.append(f"schema must be {SCHEMA}")
    need(doc, "stage", str, "")
    need(doc, "title", str, "")
    for k in ("steps", "outputs", "views", "labels"):
        if not isinstance(doc.get(k), list):
            bad.append(f"{k} must be a list")
            return bad
    ids: dict[str, set] = {}

    def ident(coll: str, d, where: str) -> str | None:
        if not isinstance(d, dict):
            bad.append(f"{where} must be an object")
            return None
        if not isinstance(d.get("id"), str) or not ID.match(d["id"]):
            bad.append(f"{where}.id must match {ID.pattern}")
            return None
        if d["id"] in ids.setdefault(coll, set()):
            bad.append(f"{where}.id {d['id']!r} is used twice")
        ids[coll].add(d["id"])
        return d["id"]

    for i, d in enumerate(doc["labels"]):
        if ident("labels", d, f"labels[{i}]"):
            need(d, "text", str, f"labels[{i}]")
            if d.get("kind") not in LABEL_KINDS:
                bad.append(f"labels[{i}].kind must be one of {', '.join(LABEL_KINDS)}")
    for i, d in enumerate(doc["outputs"]):
        if ident("outputs", d, f"outputs[{i}]"):
            need(d, "path", str, f"outputs[{i}]")
            if d.get("kind") not in OUTPUT_KINDS:
                bad.append(f"outputs[{i}].kind must be one of {', '.join(OUTPUT_KINDS)}")
            if isinstance(d.get("path"), str) and (d["path"].startswith("/") or ".." in d["path"].split("/") or "\\" in d["path"]
                                                   or ":" in d["path"]):
                bad.append(f"outputs[{i}].path must be relative with / separators")
            for k in ("rows", "bytes"):
                if k in d and (not isinstance(d[k], int) or isinstance(d[k], bool) or d[k] < 0):
                    bad.append(f"outputs[{i}].{k} must be a non-negative integer")
    def held_fields(d, where: str) -> None:
        if "held" in d and not isinstance(d["held"], bool):
            bad.append(f"{where}.held must be a boolean")
        for k in ("held_reason", "held_reason_ko"):
            if k in d and not isinstance(d[k], str):
                bad.append(f"{where}.{k} must be a string")
            if k in d and d.get("held") is not True:
                bad.append(f"{where}.{k} needs held: true")

    for i, d in enumerate(doc["outputs"]):
        if isinstance(d, dict):
            held_fields(d, f"outputs[{i}]")
    for i, d in enumerate(doc["steps"]):
        if ident("steps", d, f"steps[{i}]"):
            need(d, "title", str, f"steps[{i}]")
            if d.get("status") not in STEP_STATUS:
                bad.append(f"steps[{i}].status must be one of {', '.join(STEP_STATUS)}")
            for o in d.get("outputs", []):
                if o not in ids.get("outputs", ()):
                    bad.append(f"steps[{i}].outputs names unknown output {o!r}")
    for i, d in enumerate(doc["outputs"]):
        if isinstance(d, dict) and d.get("step") and d["step"] not in ids.get("steps", ()):
            bad.append(f"outputs[{i}].step names unknown step {d['step']!r}")
    for i, d in enumerate(doc["views"]):
        w = f"views[{i}]"
        if not ident("views", d, w):
            continue
        need(d, "title", str, w)
        held_fields(d, w)
        held_out = {o["id"] for o in doc["outputs"] if isinstance(o, dict) and o.get("held") is True and "id" in o}
        if d.get("source") in held_out and d.get("held") is not True:
            bad.append(f"{w} reads held output {d['source']!r} and must be held too")
        for lab in d.get("labels", []):
            if lab not in ids.get("labels", ()):
                bad.append(f"{w}.labels names unknown label {lab!r}")
        kind = d.get("kind")
        if kind not in VIEW_KINDS:
            bad.append(f"{w}.kind must be one of {', '.join(VIEW_KINDS)}")
        elif kind == "table":
            if d.get("source") not in ids.get("outputs", ()):
                bad.append(f"{w}.source must name an output")
            cols = d.get("columns")
            if not isinstance(cols, list) or not cols:
                bad.append(f"{w}.columns must be a non-empty list")
            else:
                for c in cols:
                    if not isinstance(c, dict) or not isinstance(c.get("key"), str) or not isinstance(c.get("title"), str) \
                            or c.get("type") not in COL_TYPES:
                        bad.append(f"{w}.columns entries need key, title and a type of {', '.join(COL_TYPES)}")
                        break
            if len(d.get("rows", [])) > PREVIEW_ROWS:
                bad.append(f"{w}.rows holds at most {PREVIEW_ROWS} rows")
        elif kind == "counts":
            items = d.get("items")
            if not isinstance(items, list) or any(not isinstance(x, dict) or not isinstance(x.get("key"), str)
                                                  or not isinstance(x.get("value"), (int, float)) for x in items):
                bad.append(f"{w}.items must be a list of {{key, value}}")
        elif kind == "chart":
            if d.get("chart") not in CHARTS:
                bad.append(f"{w}.chart must be one of {', '.join(CHARTS)}")
            if not d.get("series") and d.get("source") not in ids.get("outputs", ()):
                bad.append(f"{w} needs inline series or a source output")
        elif kind == "precision":
            for k in ("sample_n", "correct", "partly", "wrong"):
                if not isinstance(d.get(k), int):
                    bad.append(f"{w}.{k} must be an integer")
        elif kind == "text" and not isinstance(d.get("markdown"), str):
            bad.append(f"{w}.markdown must be a string")
    return bad


# ---------------------------------------------------------------------------------------------- auto


def _iter_rows(path: Path, limit: int | None = None):
    suffix = path.suffix.lower()
    n = 0
    with path.open(encoding="utf-8", newline="") as fh:
        if suffix == ".jsonl":
            for line in fh:
                if line.strip():
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(r, dict):
                        yield r
                        n += 1
                        if limit and n >= limit:
                            return
        else:
            for r in csv.DictReader(fh, delimiter="\t" if suffix == ".tsv" else ","):
                yield dict(r)
                n += 1
                if limit and n >= limit:
                    return


def _count_rows(path: Path) -> int | None:
    if path.stat().st_size > COUNT_LIMIT:
        return None
    with path.open("rb") as fh:
        n = sum(1 for _ in fh)
    return max(0, n - 1) if path.suffix.lower() in (".csv", ".tsv") else n


def _col_type(key: str, values: list) -> str:
    vals = [v for v in values if v not in (None, "")]
    if vals and all(isinstance(v, str) and UNIT_ID.match(v) and ".A" in v for v in vals):
        return "unit_id"
    if vals and key in LAW_COLS and all(isinstance(v, str) and UNIT_ID.match(v) and ".A" not in v for v in vals):
        return "law_id"
    if vals and all(isinstance(v, bool) for v in vals):
        return "bool"
    if vals and all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
        return "int"
    if vals and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
        return "number"
    if vals and all(isinstance(v, str) for v in vals):
        try:
            nums = [float(v) for v in vals]
        except ValueError:
            return "date" if all(re.match(r"^\d{4}-\d{2}-\d{2}$", v) for v in vals) else "text"
        return "int" if all(x == int(x) and re.match(r"^-?\d+$", v) for x, v in zip(nums, vals)) else "number"
    return "text"


def _cell(v):
    return v if isinstance(v, (int, float, bool)) or v is None else (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))[:200]


def auto(directory: Path, stage: str, title: str, counts: dict | None = None, descriptions: dict | None = None,
         precision: dict | None = None, labels: list[str] | None = None, step_title: str = "", title_ko: str = "",
         summary: str = "", run_id: str | None = None, extra_outputs: dict[str, str] | None = None,
         skip: tuple[str, ...] = (FILE, "manifest.json", "survey_manifest.json", "reader_manifest.json")) -> Path:
    """Write `directory/view.json` for a stage that left its files in `directory`: one step holding `counts`; one output
    per result file (table kinds get a row count); a counts view; a precision view; and a table view with inferred
    columns per csv, tsv or jsonl file. `extra_outputs` {output id: kind} overrides the kind of a file by name stem."""
    d = Path(directory)
    v = View(stage, title, title_ko, run_id, summary, labels)
    step = v.step("run", step_title or title, counts=_flat(counts or {}))
    tables = []
    for p in sorted(d.iterdir() if d.is_dir() else []):
        if p.name in skip or p.name.endswith(".tmp") or p.name.startswith(".") or p.name in ("logs", "work", "progress"):
            continue
        oid = re.sub(r"[^a-z0-9_]+", "_", p.stem.lower()).strip("_") or "file"
        if not ID.match(oid):
            oid = "f_" + oid
        while any(o["id"] == oid for o in v.doc["outputs"]):
            oid += "_"
        if p.is_dir():
            v.output(oid, p.name + "/", "directory", step="run")
            continue
        suffix = p.suffix.lower()
        kind = "table" if suffix in (".csv", ".tsv", ".jsonl") else "json" if suffix == ".json" else \
            "markdown" if suffix == ".md" else "text" if suffix in (".txt", ".log") else "file"
        rows = _count_rows(p) if kind == "table" else None
        v.output(oid, p.name, kind, rows=rows, bytes=p.stat().st_size, step="run")
        if kind == "table" and rows != 0:
            tables.append((oid, p, rows))
    step["outputs"] = [o["id"] for o in v.doc["outputs"]]
    if counts:
        v.counts("counts", "Counts", counts, descriptions, labels=None)
    if precision and precision.get("sample_n") is not None:
        v.precision("precision", "Precision of the hand-judged sample", precision)
    for oid, p, rows in tables:
        sample = list(_iter_rows(p, PREVIEW_ROWS))
        if not sample:
            continue
        keys = list(sample[0])
        cols = [col(k, k, _col_type(k, [r.get(k) for r in sample])) for k in keys]
        v.table(oid + "_table", p.name, oid, cols, [{k: _cell(r.get(k)) for k in keys} for r in sample], total=rows)
    return v.write(d)


def _flat(counts: dict) -> dict:
    out = {}
    for k, val in counts.items():
        if isinstance(val, dict):
            out.update({f"{k}.{k2}": v2 for k2, v2 in val.items() if isinstance(v2, (int, float)) and not isinstance(v2, bool)})
        elif isinstance(val, (int, float)) and not isinstance(val, bool):
            out[k] = val
    return out
