# SPDX-License-Identifier: Apache-2.0
"""Read verdict files (one JSON object per line, see prompts/f6_judge/rubric.md) and summarise them."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ITEMS = ("conditions", "exception", "modality", "actors", "numbers", "references", "over_claim")
ERROR_TYPES = ("polarity", "binding", "sense", "scope", "missing", "over-claim")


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
            sc = v.get("scores")
            if not isinstance(sc, dict) or set(sc) - set(ITEMS):
                problems.append(f"{where}: scores missing or has unknown items")
                continue
            bad = [k for k, s in sc.items() if s not in (0, 1, 2, None)]
            if bad:
                problems.append(f"{where}: scores outside 0/1/2/null: {bad}")
                continue
            errs = v.get("errors") or []
            unknown = [e.get("type") for e in errs if not isinstance(e, dict) or e.get("type") not in ERROR_TYPES]
            if unknown:
                problems.append(f"{where}: unknown error types {unknown}")
                continue
            v.setdefault("judge", Path(path).stem)
            rows.append(v)
    return rows, problems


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
    return {"judgements": len(use), "packets": len(by_packet), "judges": judges, "per_code": codes,
            "error_types": by_type, "agreement": agreement}


def format_summary(s: dict) -> str:
    L = [f"judgements {s['judgements']} on {s['packets']} packets, judges: {', '.join(s['judges']) or '-'}",
         "", "per code (review candidates are for a human reader, not verdicts on the law)"]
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


def format_mutants(m: dict) -> str:
    L = ["seeded mutants", f"  found {m['found']} of {m['mutants_judged']} (rate {m['found_rate']})"]
    for op, d in sorted(m["per_operator"].items()):
        L.append(f"  {op}: found {d['found']}/{d['n']}, expected error type named {d['type_match']}")
    L.append(f"  unaltered packets flagged: {m['controls_flagged']}/{m['controls_judged']} (rate {m['control_flag_rate']})")
    return "\n".join(L)
