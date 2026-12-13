# SPDX-License-Identifier: Apache-2.0
"""clauses.jsonl, notes.jsonl and findings.jsonl (export.md §5) from the rule-based outputs of a run.

Only analysis values leave this module: unit ids, law ids, dates, codes, numbers, defined terms and
[start, end) positions in unit text. Phrases, sentences, headings and free-text reasons of the inputs are turned
into positions or dropped. A row whose unit is not in the export, or whose text does not match, is left out."""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from lawlean.corpus import buchik
from lawlean.export.serial import json_line, uid_key

ROOT = Path(__file__).resolve().parents[2]
# outcomes of conflict candidates proved in Lean, one file per law bundle (lean/Lawlean/<bundle>/conflicts.json)
LEAN_OUTCOMES = ROOT / "lean" / "Lawlean"
UID = re.compile(r"^[LROJ][0-9A-Za-z_]+(@[0-9]+)?(\.[APISHY][0-9]+(_[0-9]+)?)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# files (relative to a run directory) that make it a clauses or an analysis input
CLAUSE_FILES = ("clauses.jsonl",)
ANALYSIS_FILES = (
    "legal/mutatis.jsonl", "legal/deeming.jsonl", "legal/periods.jsonl", "legal/cc_decisions.jsonl",
    "legal/transitional.jsonl", "legal/ultra_vires.csv", "legal/term_scope_conflicts.csv", "temporal/drift.csv",
    "open_texture/registry.jsonl", "implicit_terms.jsonl", "analysis/broken_refs.csv", "analysis/delegation_gaps.csv",
    "analysis/unanchored_subordinate.csv", "analysis/unsanctioned_duties.csv", "analysis/sanction_map.csv",
    "conflicts/conflicts.json",
)


def law_of(uid: str) -> str:
    return uid.partition(".")[0]


def _uids(value) -> list[str]:
    """The unit and law ids in a list-like cell, in natural order."""
    parts = value if isinstance(value, list) else re.split(r"[;,\s]+", str(value or ""))
    return sorted({p for p in parts if UID.match(p)}, key=uid_key)


def _jsonl(path: Path):
    if path.is_file():
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)


def _csv(path: Path):
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)


def _find(text: str, part: str, after: int = 0) -> list[int] | None:
    at = text.find(part, after) if part else -1
    return [at, at + len(part)] if at >= 0 else None


def lean_outcomes(root: Path = LEAN_OUTCOMES) -> dict[frozenset, dict]:
    """Detector candidates closed by a Lean proof, keyed by the pair of units."""
    out: dict[frozenset, dict] = {}
    for f in sorted(root.glob("*/conflicts.json")):
        for it in json.loads(f.read_text(encoding="utf-8")).get("items", []):
            if it.get("source") == "06_conflicts" and it.get("proved"):
                out[frozenset((it["a"], it["b"]))] = it
    return out


def _put(rec: dict, **values) -> dict:
    rec.update({k: v for k, v in values.items() if v not in (None, "", [])})
    return rec


def _ordered(lines: set[str]) -> list[str]:
    """By unit uid, kind, then the line itself (export.md §3); identical rows are written once."""
    def key(line: str):
        rec = json.loads(line)
        return uid_key(rec["unit"]), rec["kind"], line
    return sorted(lines, key=key)


class Extras:
    """Input rows grouped by law; `records(law, texts)` turns them into export records."""

    def __init__(self, clauses: Path | None, analysis: Path | None, laws: set[str]) -> None:
        self.clauses: dict[str, list] = defaultdict(list)
        self.rows: dict[str, list] = defaultdict(list)  # law -> (source file, row)
        self.dropped = 0
        self.lean = lean_outcomes()
        if clauses:
            for r in _jsonl(clauses / "clauses.jsonl"):
                if law_of(r["uid"]) in laws:
                    # kept as text until the law is written: a corpus run has over a million rows
                    self.clauses[law_of(r["uid"])].append(json.dumps(r, ensure_ascii=False))
        if not analysis:
            return
        # source file -> the column(s) naming the law(s) a row belongs to
        sources = {
            "legal/mutatis.jsonl": ("src",), "legal/deeming.jsonl": ("src",), "legal/periods.jsonl": ("src",),
            "legal/cc_decisions.jsonl": ("target",), "legal/transitional.jsonl": ("law",),
            "legal/ultra_vires.csv": ("lower",), "legal/term_scope_conflicts.csv": ("a", "b"),
            "temporal/drift.csv": ("src",), "open_texture/registry.jsonl": ("unit",),
            "implicit_terms.jsonl": ("unit",), "analysis/broken_refs.csv": ("src",),
            "analysis/delegation_gaps.csv": ("article",),
            "analysis/unanchored_subordinate.csv": ("parent_article",),
            "analysis/unsanctioned_duties.csv": ("article",), "analysis/sanction_map.csv": ("sanction_unit",),
            "conflicts/conflicts.json": ("a", "b"),
        }
        for name, keys in sources.items():
            path = analysis / name
            if name.endswith(".csv"):
                rows = _csv(path)
            elif name.endswith(".json"):
                rows = json.loads(path.read_text(encoding="utf-8"))["items"] if path.is_file() else []
            else:
                rows = _jsonl(path)
            for r in rows:
                for law in sorted({law_of(str(r.get(k) or "")) for k in keys} & laws):
                    self.rows[law].append((name, r))

    def records(self, law: str, texts: dict[str, str]) -> dict[str, list[str]]:
        """name -> sorted JSON lines of the files of one law."""
        clauses = [c for c in (self._clause(json.loads(r), texts) for r in self.clauses.pop(law, [])) if c]
        notes: set[str] = set()
        findings: set[str] = set()
        periods: dict[tuple, int] = {}
        for name, r in self.rows.get(law, []):
            out = findings
            if name in ("legal/mutatis.jsonl", "legal/deeming.jsonl", "legal/periods.jsonl",
                        "legal/cc_decisions.jsonl", "legal/transitional.jsonl", "open_texture/registry.jsonl",
                        "implicit_terms.jsonl", "analysis/sanction_map.csv"):
                out = notes
            rec = self._row(name, r, law, texts, periods)
            if rec is None:
                self.dropped += 1
                continue
            out.add(json_line(rec))
        return {
            "clauses": [json_line(c) for c in sorted(clauses, key=lambda c: (uid_key(c["uid"]), c["n"]))],
            "notes": _ordered(notes),
            "findings": _ordered(findings),
        }

    def _clause(self, r: dict, texts: dict[str, str]) -> dict | None:
        text = texts.get(r["uid"])
        if text is None or text[r["start"]:r["end"]] != r["text"]:
            self.dropped += 1
            return None
        pred = r.get("predicate") or {}
        roles = [{"role": c["role"], "span": [c["start"], c["end"]], "head": c.get("head_start", c["start"])}
                 for c in r.get("candidates") or []]
        return _put({"uid": r["uid"], "n": r["c"], "span": [r["start"], r["end"]], "kind": r["kind"],
                     "modality": r["modality"], "proviso": bool(r.get("proviso"))},
                    conj=r.get("conj"), roles=roles,
                    predicate=[pred["start"], pred["end"]] if "start" in pred else None)

    def _row(self, name: str, r: dict, law: str, texts: dict[str, str], periods: dict) -> dict | None:
        def unit(value) -> str | None:
            """The id, if it names this law or one of its units."""
            value = str(value or "")
            return value if value == law or value in texts else None

        if name == "conflicts/conflicts.json":
            a, b = str(r.get("a") or ""), str(r.get("b") or "")
            if (law_of(a) == law and unit(a) is None) or not UID.match(a):
                return None
            bucket, resolution, winner = r.get("bucket"), r.get("resolution"), r.get("winner")
            proved = self.lean.get(frozenset((a, b)))
            if proved:  # closed by a Lean proof: the proved outcome replaces the rule's choice
                bucket, resolution, winner = "lean_proved", proved["resolution"], proved.get("winner")
            return _put({"kind": "conflict", "unit": a}, refs=_uids([b]), conflict=r.get("kind"),
                        bucket=bucket, rule_resolution=r.get("rule_resolution"),
                        resolution=resolution, winner=(_uids([winner or ""]) or [None])[0],
                        llm_verdict=r.get("llm_verdict"))
        if name == "legal/term_scope_conflicts.csv":
            a, b = r["a"], r["b"]
            if not (UID.match(a) and UID.match(b)) or (law_of(a) == law and unit(a) is None):
                return None
            return _put({"kind": "term_conflict", "unit": a}, refs=[b], term=r["term"], relation=r["relation"])
        if name == "legal/transitional.jsonl":
            number = re.match(r"제(\d+)조(?:의(\d+))?", r.get("label") or "")
            date = str(r.get("buchik") or "")
            date = f"{date[:4]}-{date[4:6]}-{date[6:]}" if re.match(r"^\d{8}$", date) else date
            return _put({"kind": "transitional", "unit": law, "buchik_index": r["buchik_index"],
                         "applies_old": bool(r.get("applies_old"))},
                        date=date if DATE.match(date) else None,
                        article=".".join(x for x in number.groups() if x) if number else None)

        key = {"legal/cc_decisions.jsonl": "target", "open_texture/registry.jsonl": "unit",
               "implicit_terms.jsonl": "unit", "legal/ultra_vires.csv": "lower",
               "analysis/delegation_gaps.csv": "article", "analysis/unanchored_subordinate.csv": "parent_article",
               "analysis/unsanctioned_duties.csv": "article",
               "analysis/sanction_map.csv": "sanction_unit"}.get(name, "src")
        value = str(r.get(key) or "")
        if name == "legal/cc_decisions.jsonl" and buchik.is_buchik_uid(value):
            value = law
        u = unit(value)
        if u is None:
            return None
        text = texts.get(u, "")
        if name == "legal/mutatis.jsonl":
            pairs = [[_find(text, a), _find(text, b)] for a, b in r.get("substitutions") or []]
            return _put({"kind": "mutatis", "unit": u, "partial": bool(r.get("partial")),
                         "mutatis_mutandis": bool(r.get("mutatis_mutandis"))},
                        refs=_uids(r.get("targets")), substitutions=[p for p in pairs if all(p)])
        if name == "legal/deeming.jsonl":
            return _put({"kind": r["kind"], "unit": u}, span=_find(text, r.get("sentence", "")))
        if name == "legal/periods.jsonl":
            surface = r.get("surface", "")
            span = _find(text, surface, periods.get((u, surface), 0))
            if span:
                periods[u, surface] = span[1]
            return _put({"kind": "period", "unit": u}, span=span, amount=r.get("amount"), period_unit=r.get("unit"),
                        open_texture=True if r.get("open_texture") else None)
        if name == "legal/cc_decisions.jsonl":
            date = lambda v: v if v and DATE.match(str(v)) else None  # noqa: E731
            return _put({"kind": "cc_decision", "unit": u}, decision=r.get("kind"), decided=date(r.get("decided")),
                        case_no=r.get("case_no"), action_date=date(r.get("action_date")))
        if name == "open_texture/registry.jsonl":
            return _put({"kind": "open_texture", "unit": u, "category": r["category"]},
                        span=_find(text, r["phrase"]), precedents=sorted(r.get("precedents") or []))
        if name == "implicit_terms.jsonl":
            targets = [{"target": c["target"], "kind": c["kind"], "conf_pct": round(c["conf"] * 100)}
                       for c in r.get("candidates") or []]
            return _put({"kind": "candidate_definition", "unit": u, "targets": targets},
                        span=_find(text, r["term"]))
        if name == "analysis/sanction_map.csv":
            span = _find(text, r.get("surface", ""))
            return _put({"kind": "sanction", "unit": u}, refs=_uids(r.get("violated")), span=span)
        if name == "analysis/broken_refs.csv":
            return _put({"kind": "broken_ref", "unit": u}, refs=_uids(r.get("target")),
                        span=_find(text, r.get("surface", "")))
        if name == "temporal/drift.csv":
            verdict, _, flag = str(r.get("verdict", "")).partition("|")
            date = lambda v: v if v and DATE.match(v) else None  # noqa: E731
            return _put({"kind": "drift", "unit": u, "verdict": verdict}, refs=_uids(r.get("target_missing")),
                        span=_find(text, r.get("surface", "")), removed_by_date=date(r.get("removed_by_date")),
                        last_version_with_target=date(r.get("last_version_with_target")),
                        ambiguous_pre1970=True if flag else None)
        if name == "legal/ultra_vires.csv":
            return _put({"kind": "ultra_vires", "unit": u}, refs=_uids(r.get("cited_upper")))
        if name == "analysis/delegation_gaps.csv":
            return _put({"kind": "delegation_gap", "unit": u}, refs=_uids(r.get("subordinate")))
        if name == "analysis/unanchored_subordinate.csv":
            return _put({"kind": "unanchored_subordinate", "unit": u}, refs=_uids(r.get("citing_examples")),
                        n_citing=int(r.get("n_citing") or 0))
        return {"kind": "unsanctioned_duty", "unit": u}
