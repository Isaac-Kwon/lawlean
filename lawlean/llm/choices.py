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

    def __init__(self, problems: list[str], raw) -> None:
        super().__init__("ranked: " + "; ".join(problems[:5]))
        self.raw = raw


def _enum(node: dict) -> list:
    """The options of a ranked field of a schema."""
    return node["items"]["properties"]["label"]["enum"]


def _rows(result: dict, name: str) -> list[dict]:
    rows = result.get(name)
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def apply(task: str, result, schema: dict, prompt: str = "", exists=None) -> list[str]:
    """Check the ranked fields of a fresh answer and put the first choice in place of each (in `result` itself).
    `prompt`: the request, for the options that depend on the input (unit ids); `exists(uid)`: whether the document
    that is asked about has this unit. Returns the problems."""
    if not isinstance(result, dict):
        return []
    out: list[str] = []
    props = schema.get("properties", {})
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

        if task == "conflict":
            out += ranked.take_first(result, "verdict", _enum(props["verdict"]))
            out += ranked.take_first(result, "resolution", _enum(props["resolution"]))
            out += ranked.take_first(result, "winner", known, "the unit ids of the input, or null")
        for row in _rows(result, "decisions") if task == "refcheck" else []:
            out += ranked.take_first(row, "target", known, "the unit ids of the input, or null")
            if "broken_p" in row:
                out += [f"broken_p: {b}" for b in ranked.check_p(row["broken_p"])]
    elif task == "holding":
        holding = props["holdings"]["items"]["properties"]
        for row in _rows(result, "holdings"):
            out += ranked.take_first(row, "rule_type", _enum(holding["rule_type"]))
            if isinstance(row.get("threshold"), dict):
                out += ranked.take_first(row["threshold"], "bound", _enum(holding["threshold"]["properties"]["bound"]))
    return out


# ---------- refcheck review list ----------
LIST_NAME = "review_list.csv"
LIST_COLUMNS = ["article", "src", "surface", "target", "target_p", "target_margin", "other_targets", "broken", "broken_p",
                "reason"]


def refcheck_rows(folder: Path, sort: str | None = None) -> list[dict]:
    """One row per decision of the answers in llm/refcheck (the last good answer of an article). Review candidates."""
    answers: dict[str, dict] = {}
    for f in sorted(Path(folder).glob("*.jsonl")):
        for line in f.open(encoding="utf-8"):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("ok") and isinstance(r.get("result"), dict):
                answers[r["key"]] = r["result"]
    rows = []
    for key, result in answers.items():
        for d in _rows(result, "decisions"):
            got = ranked.read(d, "target")
            p, m = ranked.p1(got), ranked.margin(got)
            rows.append((got, {"article": key, "src": d.get("src"), "surface": d.get("surface"), "target": d.get("target"),
                               "target_p": p, "target_margin": m, "other_targets": ranked.others(got),
                               "broken": d.get("broken"), "broken_p": d.get("broken_p"), "reason": d.get("reason")}))
    if sort:
        rows.sort(key=lambda x: ranked.sort_key(x[0], sort))
    return [r for _, r in rows]


def write_refcheck_list(folder: Path, sort: str | None = None) -> tuple[Path, int]:
    rows = refcheck_rows(folder, sort)
    path = Path(folder) / LIST_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LIST_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return path, len(rows)
