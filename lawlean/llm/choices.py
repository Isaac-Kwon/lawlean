# SPDX-License-Identifier: Apache-2.0
"""Which fields of the per-article tasks (scripts/04_llm_batch.py) are ranked choices, how a fresh answer is checked and
stored, and the review list of the refcheck answers. The form and the validator are in lawlean/llm/ranked.py."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from lawlean.llm import ranked
from lawlean.llm.ollama import OllamaError

RE_UID = re.compile(r"[LROJ]\d+(?:@\d+)?(?:\.[A-Z]+\d+(?:_\d+)?)*")


class Invalid(OllamaError):
    """A model answer whose ranked choices break the form. It counts as a failed answer (a rerun asks again)."""

    def __init__(self, problems: list[str], raw, rejected: list[dict] | None = None) -> None:
        super().__init__("ranked: " + "; ".join(problems[:5]))
        self.raw = raw
        self.rejected = rejected or []                 # targets that are not in the input or the document


# the tasks with ranked fields: their raw answer is kept beside the stored one
TASKS = ("classify", "refcheck", "conflict", "holding")
CUT = ("length", "max_tokens")                         # finish reasons of an answer that was cut off


def _enum(node: dict) -> list:
    """The options of a ranked field of a schema."""
    return node["items"]["properties"]["label"]["enum"]


def _rows(result: dict, name: str) -> list[dict]:
    rows = result.get(name)
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def apply(task: str, result, schema: dict, prompt: str = "", exists=None, rejected: list | None = None) -> list[str]:
    """Check the ranked fields of a fresh answer and put the first choice in place of each (in `result` itself).
    `prompt`: the request, for the options that depend on the input (unit ids); `exists(uid)`: whether the document
    that is asked about has this unit; `rejected` collects the targets that are refused. Returns the problems of the
    form. Figures that alone are wrong are no problem: p becomes null and the answer is marked `p_invalid`."""
    if not isinstance(result, dict):
        return []
    out: list[str] = []
    props = schema.get("properties", {})
    nested = _rows(result, "unit_kinds") + _rows(result, "decisions") + _rows(result, "holdings")
    nested += [r["threshold"] for r in _rows(result, "holdings") if isinstance(r.get("threshold"), dict)]
    for obj in [result, *nested]:
        obj.pop("p_invalid", None)                     # set here only, never by the model
    if task == "classify":
        out += ranked.take_first(result, "category", _enum(props["category"]))
        out += ranked.take_first(result, "lean_readiness", _enum(props["lean_readiness"]))
        kinds = _enum(props["unit_kinds"]["items"]["properties"]["kind"])
        for row in _rows(result, "unit_kinds"):
            out += ranked.take_first(row, "kind", kinds)
    elif task in ("refcheck", "conflict"):
        ids = set(RE_UID.findall(prompt))

        def known(x) -> bool:
            return x is None or (isinstance(x, str) and (x in ids or bool(exists and exists(x))))

        def note(value, **where) -> None:
            if rejected is None:
                return
            for c in value if isinstance(value, list) else []:
                if isinstance(c, dict) and "label" in c and not known(c["label"]):
                    rejected.append({**where, "label": c["label"]})

        if task == "conflict":
            out += ranked.take_first(result, "verdict", _enum(props["verdict"]))
            out += ranked.take_first(result, "resolution", _enum(props["resolution"]))
            note(result.get("winner"), field="winner")
            out += ranked.take_first(result, "winner", known, "the unit ids of the input, or null")
        for row in _rows(result, "decisions") if task == "refcheck" else []:
            is_ranked = isinstance(row.get("target"), list)
            note(row.get("target"), field="target", src=row.get("src"), surface=row.get("surface"))
            out += ranked.take_first(row, "target", known, "the unit ids of the input, or null")
            if ("broken_p" in row and ranked.check_p(row["broken_p"])) or (is_ranked and "broken_p" not in row):
                row["broken_p"] = None
                row["p_invalid"] = True
    elif task == "holding":
        holding = props["holdings"]["items"]["properties"]
        for row in _rows(result, "holdings"):
            out += ranked.take_first(row, "rule_type", _enum(holding["rule_type"]))
            if isinstance(row.get("threshold"), dict):
                out += ranked.take_first(row["threshold"], "bound", _enum(holding["threshold"]["properties"]["bound"]))
    if any(obj.get("p_invalid") for obj in nested):
        result["p_invalid"] = True
    return out


# ---------- refcheck review list ----------
LIST_NAME = "review_list.csv"
REJECTED_NAME = "rejected_targets.csv"
LIST_COLUMNS = ["article", "src", "surface", "target", "p_group", "target_p", "target_margin", "other_targets", "broken",
                "broken_p", "reason"]
REJECTED_COLUMNS = ["article", "field", "src", "surface", "label"]


def last_records(folder: Path) -> dict[str, dict]:
    """The last record of every key in a folder of answer files; a good answer is not replaced by a later failure."""
    out: dict[str, dict] = {}
    for f in sorted(Path(folder).glob("*.jsonl")):
        for line in f.open(encoding="utf-8"):
            try:
                r = json.loads(line)
                key = r["key"]
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
            if r.get("ok") or not out.get(key, {}).get("ok"):
                out[key] = r
    return out


def rejected_rows(records: dict[str, dict]) -> list[dict]:
    """The refused targets of the articles that still have no good answer: a real target outside the input shows here."""
    return [{"article": key, "field": x.get("field"), "src": x.get("src"), "surface": x.get("surface"), "label": x.get("label")}
            for key, r in records.items() if not r.get("ok") for x in r.get("rejected_targets") or []]


def refcheck_rows(folder: Path, sort: str | None = None) -> list[dict]:
    """One row per decision of the answers in llm/refcheck (the last good answer of an article). Review candidates."""
    rows = []
    for key, r in last_records(folder).items():
        if not r.get("ok") or not isinstance(r.get("result"), dict):
            continue
        for d in _rows(r["result"], "decisions"):
            got = ranked.read(d, "target")
            rows.append((d, {"article": key, "src": d.get("src"), "surface": d.get("surface"), "target": d.get("target"),
                             "p_group": ranked.p_group(d, "target"), "target_p": ranked.p1(got),
                             "target_margin": ranked.margin(got), "other_targets": ranked.others(got),
                             "broken": d.get("broken"), "broken_p": d.get("broken_p"), "reason": d.get("reason")}))
    if sort:
        rows.sort(key=lambda x: ranked.sort_key(x[0], "target", sort))
    return [r for _, r in rows]


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def write_refcheck_list(folder: Path, sort: str | None = None) -> tuple[Path, int, dict]:
    """(path, rows, {"p_invalid": n, "rejected_targets": n}); the refused targets go to rejected_targets.csv."""
    rows = refcheck_rows(folder, sort)
    path = Path(folder) / LIST_NAME
    _write_csv(path, LIST_COLUMNS, rows)
    refused = rejected_rows(last_records(folder))
    _write_csv(Path(folder) / REJECTED_NAME, REJECTED_COLUMNS, refused)
    return path, len(rows), {"p_invalid": sum(r["p_group"] == "p_invalid" for r in rows), "rejected_targets": len(refused)}
