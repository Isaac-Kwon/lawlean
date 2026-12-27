# SPDX-License-Identifier: Apache-2.0
"""Read verdict files (one JSON object per line, see prompts/f6_judge/rubric.md) and summarise them."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llm import ranked

ITEMS = ("conditions", "exception", "modality", "actors", "numbers", "references", "over_claim")
ERROR_TYPES = ("polarity", "binding", "sense", "scope", "missing", "over-claim")
SCHEMA_V2 = "lawlean.judge-verdict/v2"       # v1 rows have no `schema` key (and an `overall` score, ignored)
SCHEMA_V3 = "lawlean.judge-verdict/v3"       # each score is a ranked list of 0/1/2 with p (lawlean/llm/ranked.py)
SCORES = (0, 1, 2)
FIELDS = ("reading", "assumptions", "questions", "xrefs", "lean", None)


class UnsupportedVerdicts(ValueError):
    """A verdict file of a format this reader does not know."""


def read_verdicts(paths: list[Path]) -> tuple[list[dict], list[str]]:
    """Rows (with `judge` defaulting to the file stem) and a list of problems; bad rows are dropped, not repaired."""
    rows, problems = [], []
    for path in paths:
        for n, ln in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if not ln.strip():
                continue
            where = f"{Path(path).name}:{n}"
            try:
                v = json.loads(ln)
            except json.JSONDecodeError as e:
                problems.append(f"{where}: not JSON ({e.msg})")
                continue
            if not isinstance(v, dict) or "packet_id" not in v:
                problems.append(f"{where}: no packet_id")
                continue
            if v.get("schema") not in (None, SCHEMA_V2, SCHEMA_V3):
                raise UnsupportedVerdicts(f"{where}: verdict format {v['schema']!r} is not supported (this reader reads "
                                          f"{SCHEMA_V3!r}, {SCHEMA_V2!r} and the older format without a schema key)")
            sc = v.get("scores")
            if not isinstance(sc, dict) or set(sc) - set(ITEMS):
                problems.append(f"{where}: scores missing or has unknown items")
                continue
            if v.get("schema") == SCHEMA_V3:
                wrong = _first_choices(v)
                if wrong:
                    problems.append(f"{where}: {'; '.join(wrong[:3])}")
                    continue
                sc = v["scores"]
            bad = [k for k, s in sc.items() if s not in (0, 1, 2, None)]
            if bad:
                problems.append(f"{where}: scores outside 0/1/2/null: {bad}")
                continue
            errs = v.get("errors") or []
            unknown = [e.get("type") for e in errs if not isinstance(e, dict) or e.get("type") not in ERROR_TYPES]
            if unknown:
                problems.append(f"{where}: unknown error types {unknown}")
                continue
            if v.get("schema") and any(e.get("field") not in FIELDS for e in errs):
                problems.append(f"{where}: an error names an unknown field")
                continue
            v.setdefault("judge", re.sub(r"[_-]\d+$", "", Path(path).stem))     # one judge, one file per packet file
            rows.append(v)
    return rows, problems


def _first_choices(v: dict) -> list[str]:
    """A v3 row: put the first choice of every score (and of an error type given as a list) in its place, and keep the
    lists in `scores_ranked` and `type_ranked`. Figures that alone are wrong become null and the row is marked
    `p_invalid` (the verdict file keeps what the judge wrote). Returns the problems of the form."""
    out, kept, invalid = [], {}, False
    v.pop("p_invalid", None)
    for k, s in v["scores"].items():
        if s is None:
            continue
        if not isinstance(s, list):
            out.append(f"score {k}: a ranked list or null is expected")
            continue
        got, wrong_p, bad = ranked.accept(s, SCORES, "0/1/2")
        out += [f"score {k}: {b}" for b in bad]
        if got:
            kept[k] = got
            invalid = invalid or wrong_p
    for e in v.get("errors") or []:
        if isinstance(e, dict):
            e.pop("p_invalid", None)
            out += ranked.take_first(e, "type", ERROR_TYPES)
            invalid = invalid or bool(e.get("p_invalid"))
    if not out:
        v["scores_ranked"] = kept
        v["scores"] = {k: (kept[k][0]["label"] if k in kept else None) for k in v["scores"]}
        if invalid:
            v["p_invalid"] = True
    return out


def kappa(a: list, b: list) -> float | None:
    """Cohen's kappa of two equal-length label lists; None if undefined (no data or chance agreement 1)."""
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def summarize(rows: list[dict], key: dict, skip_variants: tuple = ("mut",)) -> dict:
    """Per code, per error type and per item over unaltered packets (mutants are reported by seeded.mutant_report);
    agreement when two or more judges scored the same packet."""
    def code_of(pid):
        uid = key.get(pid, {}).get("unit_id", "")
        from .sample import unit_code
        return unit_code({"unit_id": uid}) if uid else "unknown"

    def is_mut(pid):
        return str(key.get(pid, {}).get("variant", "orig")).startswith(skip_variants)

    use = [r for r in rows if not is_mut(r["packet_id"])]
    per_code: dict[str, dict] = defaultdict(lambda: {"judgements": 0, "flagged": 0, "items": defaultdict(list)})
    errors = Counter()
    for r in use:
        c = per_code[code_of(r["packet_id"])]
        c["judgements"] += 1
        c["flagged"] += bool(r.get("review_candidate"))
        for k, s in r["scores"].items():
            c["items"][k].append(s)
        for e in r.get("errors") or []:
            errors[(code_of(r["packet_id"]), e["type"])] += 1
    codes = {k: {"judgements": c["judgements"], "review_candidates": c["flagged"],
                 "candidate_rate": round(c["flagged"] / c["judgements"], 3),
                 "item_mean": {i: _mean(c["items"][i]) for i in ITEMS}} for k, c in sorted(per_code.items())}
    by_type = {t: {k: errors[(k, t)] for k in sorted(per_code) if errors[(k, t)]} for t in ERROR_TYPES}
    by_packet = defaultdict(dict)
    for r in use:
        by_packet[r["packet_id"]][r["judge"]] = r
    judges = sorted({r["judge"] for r in use})
    agreement = None
    if len(judges) >= 2:
        agreement = {}
        for i, ja in enumerate(judges):
            for jb in judges[i + 1:]:
                pids = [p for p, d in by_packet.items() if ja in d and jb in d]
                fa = [bool(by_packet[p][ja].get("review_candidate")) for p in pids]
                fb = [bool(by_packet[p][jb].get("review_candidate")) for p in pids]
                same = [(by_packet[p][ja]["scores"].get(k), by_packet[p][jb]["scores"].get(k))
                        for p in pids for k in ITEMS]
                agreement[f"{ja}|{jb}"] = {
                    "packets": len(pids), "review_candidate_kappa": kappa(fa, fb),
                    "review_candidate_agree": round(sum(x == y for x, y in zip(fa, fb)) / len(pids), 3) if pids else None,
                    "item_score_kappa": kappa([x for x, _ in same], [y for _, y in same]),
                    "disagreements": [p for p, x, y in zip(pids, fa, fb) if x != y]}
    return {"p_invalid": sum(bool(r.get("p_invalid")) for r in use), "v1_rows": sum(not r.get("schema") for r in rows), "judgements": len(use), "packets": len(by_packet), "judges": judges, "per_code": codes,
            "error_types": by_type, "agreement": agreement}


def format_summary(s: dict) -> str:
    L = ["unaltered records",
         f"judgements {s['judgements']} on {s['packets']} packets, judges: {', '.join(s['judges']) or '-'}",
         "", "per code (review candidates are for a human reader, not verdicts on the law)"]
    if s.get("p_invalid"):
        L.insert(2, f"verdicts whose probabilities were not in the form (p_invalid): {s['p_invalid']}")
    for c, d in s["per_code"].items():
        L.append(f"  {c}: {d['judgements']} judged, {d['review_candidates']} review candidates "
                 f"({d['candidate_rate']:.0%}); item means " + ", ".join(f"{k}={v}" for k, v in d["item_mean"].items()))
    L += ["", "review candidates by error type"]
    for t, d in s["error_types"].items():
        L.append(f"  {t}: {sum(d.values())}" + (f"  ({', '.join(f'{k} {v}' for k, v in d.items())})" if d else ""))
    if s["agreement"]:
        L += ["", "agreement between judges"]
        for k, d in s["agreement"].items():
            L.append(f"  {k}: {d['packets']} packets, candidate kappa {d['review_candidate_kappa']}, "
                     f"agree {d['review_candidate_agree']}, item-score kappa {d['item_score_kappa']}, "
                     f"{len(d['disagreements'])} disagreements")
    return "\n".join(L)


def _pct(x) -> str:
    return "-" if x is None else f"{x:.0%}"


def _ci(w) -> str:
    return "-" if not w else f"{w[0]:.0%}-{w[1]:.0%}"


def _format_report(m: dict) -> list[str]:
    u, a = m["unaltered"], m["altered"]
    L = [f"  false alarms on unaltered records: {u['flagged']}/{u['n']} = {_pct(u['rate'])} "
         f"(95% {_ci(u['wilson95'])}); some may be real review candidates",
         f"  detection on altered records ({a['found']}/{a['mutants_judged']} flagged), per operator:"]
    for op, d in a["per_operator"].items():
        loc = f"{d['located']}/{d['locatable']}" if d["locatable"] else "-"
        L.append(f"    {op}: flagged {d['found']}/{d['n']} = {_pct(d['rate'])} (95% {_ci(d['wilson95'])}), "
                 f"altered item named {loc}, expected type named {d['type_match']}"
                 + (f", not judged {d['not_judged']}" if d["not_judged"] else ""))
    return L


def format_mutants(m: dict) -> str:
    L = ["detection of altered records and false alarms on unaltered records"] + _format_report(m)
    for j, r in (m.get("per_judge") or {}).items():
        L += [f"judge {j}"] + _format_report(r)
    L.append("  mutants of the same record are not independent, so the intervals are narrower than the truth")
    return "\n".join(L)
