# SPDX-License-Identifier: Apache-2.0
"""A decision list learned from the labels over deterministic features of the text.

Lines are split by sentence text into train, accept and test. Candidate rules (conjunctions of at most `max_terms`
features) come from train; a candidate is accepted when its purity is at least `purity` over at least `min_n` lines of
accept, which played no part in proposing it; the precision that is reported comes from test, which played no part in
either. Copied lines are not examples. No label field is a feature.
"""
from __future__ import annotations

import csv
import hashlib
import re
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path

from lawlean.annot import record, stats, study
from lawlean.nlp import modality

SPLITS = ("train", "accept", "test")
_PARTICLE = re.compile(r"(은|는|이|가|께서|을|를|에게|도)$")
_SUBJECT = re.compile(r"([가-힣A-Za-z0-9ㆍ]+?)(?:은|는|이|가|께서)(?=\s|,)")
_PUNCT = " .,;:!?\"'“”‘’()[]「」『』<>ㆍ"


@dataclass(frozen=True)
class Params:
    purity: float = 0.95
    min_n: int = 30
    max_terms: int = 2
    train: float = 0.5
    accept: float = 0.25          # the rest is test
    seed: int = 20261225


def actors(path: Path) -> tuple[dict, list]:
    """(exact term -> class, [(suffix, class), longest first]) of vocab/actors.tsv."""
    exact, suffix = {}, []
    with Path(path).open(encoding="utf-8", newline="") as fh:
        rows = (x for x in fh if not x.startswith("#"))
        for row in csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["match"] == "exact":
                exact[row["term"]] = row["class"]
            else:
                suffix.append((row["term"], row["class"]))
    return exact, sorted(suffix, key=lambda t: -len(t[0]))


def bearer(before: str, subject: str, table: tuple[dict, list]) -> tuple[str, str]:
    """(actor class, noun) of the subject of the labelled words: the extraction's subject, else the last noun with a
    subject or topic particle before them in the sentence."""
    noun = _PARTICLE.sub("", subject.strip()) if subject else ""
    if "누구든지" in before and not noun:
        return "anyone", "누구든지"
    if not noun:
        found = _SUBJECT.findall(before)
        noun = found[-1] if found else ""
    if not noun:
        return "none", ""
    exact, suffix = table
    cls = exact.get(noun) or next((c for term, c in suffix if noun.endswith(term)), "unlisted")
    return cls, noun


class Sanctions:
    """The sanction-link input: the evidence rows of `annot_evidence` (docs/contracts/annot-evidence.md: one per span key, with
    `flags`), or plain {uid} rows naming units that a penalty provision cites as breached."""

    def __init__(self, rows: list[dict]) -> None:
        self.spans, self.units = {}, set()
        self.by_span = any("flags" in r for r in rows)
        for r in rows:
            if "flags" in r:
                if r.get("text_found", True):
                    self.spans[record.key_of(r)] = (bool(r["flags"]["sanction"]), bool(r["flags"]["sanction_direct"]))
            else:
                self.units.add(r["uid"])

    def of(self, rec: dict) -> dict:
        """{"sanction": any 형벌 or 과태료 link, "sanction_direct": a link of the "…을 위반" form}, each "yes" or "no";
        empty when the file says nothing about this span. Plain uid rows give only `sanction`."""
        if self.by_span:
            got = self.spans.get(record.key_of(rec))
            if got is None:
                return {}
            return {"sanction": "yes" if got[0] else "no", "sanction_direct": "yes" if got[1] else "no"}
        parts = rec["uid"].split(".")
        hit = any(".".join(parts[:n]) in self.units for n in range(2, len(parts) + 1))
        return {"sanction": "yes" if hit else "no"}


def features(line: study.Line, parts: tuple[str, str, str], table: tuple[dict, list], sanctions: Sanctions | None = None) -> dict:
    before, span, after = parts
    f = line.fields
    hit = modality.find(span)
    words_after, words_before = after.strip(_PUNCT).split(), before.strip(_PUNCT).split()
    obj = _PARTICLE.sub("", str(f.get("object") or "").strip())
    cls, noun = bearer(before, str(f.get("subject") or ""), table)
    out = {
        "ending": span.replace(" ", "")[-4:],
        "ending_rule": hit.rule if hit else "none",
        "verb": str(f.get("attached") or ""),
        "role": str(f.get("role") or ""),
        "frame": "+".join(line.rec["facets"]["frame"] or ["main"]),
        "next": words_after[0].strip(_PUNCT)[:2] if words_after else ".",
        "previous": words_before[-1][-3:] if words_before else "^",
        "object": obj,
        "object_head": obj[-2:],
        "bearer": cls,
        "bearer_noun": noun,
    }
    if sanctions is not None:
        out.update(sanctions.of(line.rec))
    return {k: v for k, v in out.items() if v}


def sentence_key(parts: tuple[str, str, str]) -> str:
    """Identical sentences, and sentences that differ only in numbers and spacing, get one key."""
    return re.sub(r"\d+", "0", " ".join("".join(parts).split()))


def split_of(key: str, params: Params) -> str:
    x = int(hashlib.sha256(f"{params.seed}:{key}".encode("utf-8")).hexdigest()[:8], 16) / 0x100000000
    return "train" if x < params.train else "accept" if x < params.train + params.accept else "test"


@dataclass
class Example:
    id: str
    uid: str
    codebook: str
    label: str
    feats: dict
    split: str
    weight: float = 1.0


def examples(st: study.Study, lines: list[study.Line], marked, table, params: Params = Params(),
             sanctions: Sanctions | None = None) -> tuple[list[Example], dict]:
    """Examples of the independent, located, uncontested lines, and the number of lines left out per codebook."""
    weights = {b: st.frame(b, lines).weights for b in {x.codebook for x in lines}}
    out, left = [], Counter()
    for x in lines:
        if x.copy:
            continue
        parts = marked(x.rec) if x.rec and x.tier != "contested" else None
        if not parts:
            left[x.codebook] += 1
            continue
        out.append(Example(x.rec["id"], x.uid, x.codebook, x.sense, features(x, parts, table, sanctions),
                           split_of(sentence_key(parts), params), weights[x.codebook].get(x.key, 1.0)))
    return out, dict(left)


def _terms(feats: dict, max_terms: int):
    items = sorted(feats.items())
    for n in range(1, max_terms + 1):
        yield from combinations(items, n)


def matches(terms, feats: dict) -> bool:
    return all(feats.get(k) == v for k, v in terms)


def _count(rows: list[Example], terms, label: str) -> tuple[int, int]:
    hit = [e for e in rows if matches(terms, e.feats)]
    return sum(e.label == label for e in hit), len(hit)


def _score(right: int, n: int, z: float = stats.Z95) -> dict:
    p = right / n if n else None
    ci = stats.wilson(p, n, z) if n else None
    return {"n": n, "right": right, "precision": p, "low": ci[0] if ci else None, "high": ci[1] if ci else None}


def learn(rows: list[Example], params: Params = Params()) -> dict:
    """The decision list of one codebook's examples, its held-out scores, coverage and residual."""
    by = {s: [e for e in rows if e.split == s] for s in SPLITS}
    train: dict[tuple, Counter] = {}
    for e in by["train"]:
        for t in _terms(e.feats, params.max_terms):
            train.setdefault(t, Counter())[e.label] += 1
    candidates = {}
    for t, c in train.items():
        n = sum(c.values())
        label, right = max(c.items(), key=lambda kv: (kv[1], kv[0]))
        if n >= params.min_n and right / n >= params.purity:
            candidates[t] = label
    held = {t: [0, 0] for t in candidates}
    for e in by["accept"]:
        for t in _terms(e.feats, params.max_terms):
            if t in held:
                held[t][1] += 1
                held[t][0] += e.label == candidates[t]
    passed = [(t, candidates[t], right, n) for t, (right, n) in held.items() if n >= params.min_n and right / n >= params.purity]
    passed.sort(key=lambda r: (-stats.wilson(r[2] / r[3], r[3])[0], len(r[0]), -r[3], r[0]))

    # keep a rule when it takes a line of train or accept that no earlier rule takes
    seen = by["train"] + by["accept"]
    index: dict[tuple, set] = {r[0]: set() for r in passed}
    for i, e in enumerate(seen):
        for t in _terms(e.feats, params.max_terms):
            if t in index:
                index[t].add(i)
    kept, covered = [], set()
    for t, label, right, n in passed:
        if index[t] - covered and not any(set(k) <= set(t) and lb == label for k, lb, *_ in kept):
            kept.append((t, label, right, n))
            covered |= index[t]

    z = stats.z_bonferroni(len(kept))
    first: dict[str, int] = {}
    for e in rows:
        for i, (t, *_) in enumerate(kept):
            if matches(t, e.feats):
                first[e.id] = i
                break
    rules = []
    for i, (t, label, right, n) in enumerate(kept):
        t_right, t_n = _count(by["train"], t, label)
        score = _score(*_count(by["test"], t, label))
        all_of = _score(score["right"], score["n"], z)
        rules.append({"label": label, "terms": dict(t), "train": {"n": t_n, "right": t_right}, "accept": _score(right, n),
                      "test": score, "test_low_bonferroni": all_of["low"],
                      "takes": sum(1 for v in first.values() if v == i)})
    taken_test = [e for e in by["test"] if e.id in first]
    right = sum(kept[first[e.id]][1] == e.label for e in taken_test)
    weight_all = sum(e.weight for e in by["test"])
    w_taken = sum(e.weight for e in taken_test)
    w_right = sum(e.weight for e in taken_test if kept[first[e.id]][1] == e.label)
    per_label = {}
    for label in sorted({k[1] for k in kept}):
        mine = [e for e in taken_test if kept[first[e.id]][1] == label]
        per_label[label] = _score(sum(e.label == label for e in mine), len(mine))
    return {
        "examples": {s: len(v) for s, v in by.items()},
        "candidates": {"enumerated": len(train), "tested_on_accept": len(candidates), "passed": len(passed), "kept": len(kept)},
        "rules": rules,
        "list_on_test": {**_score(right, len(taken_test)),
                         "weighted_precision": w_right / w_taken if w_taken else None},
        "per_label_on_test": per_label,
        "coverage": {"lines": len(first), "of": len(rows), "share": len(first) / len(rows) if rows else 0.0,
                     "test_share": len(taken_test) / len(by["test"]) if by["test"] else 0.0,
                     "test_weighted_share": w_taken / weight_all if weight_all else 0.0},
        "residual": [e.id for e in rows if e.id not in first],
    }


def learn_all(rows: list[Example], params: Params = Params(), progress=None) -> dict:
    books = [b for b in record.codebooks() if any(e.codebook == b for e in rows)]
    out = {}
    for n, book in enumerate(books, 1):
        out[book] = learn([e for e in rows if e.codebook == book], params)
        if progress:
            progress(n, len(books), book)
    return out


def data(result: dict, params: Params, learned_from: dict, left_out: dict) -> dict:
    """rules.json: the rules as data with what they were learned from (residual lists are a separate file)."""
    return {"schema": "lawlean.annot-rules/v1", "params": asdict(params), "learned_from": learned_from,
            "classes": {b: {**{k: v for k, v in r.items() if k != "residual"}, "residual_lines": len(r["residual"]),
                            "left_out_lines": left_out.get(b, 0)} for b, r in result.items()}}


def _pct(v) -> str:
    return "-" if v is None else f"{100 * v:.1f}%"


def markdown(d: dict, shown: int = 10) -> str:
    p = d["params"]
    out = ["# Rules learned from the labels", "",
           "The labels are silver (one model labelled them; owner-audited n = 0), and they were given on lines that an",
           "older extraction selected: a rule's purity and coverage hold for that selection, not for every predicate of the",
           "corpus. Copied lines are not examples; sentences with the same text are on one side of the split.", "",
           f"Accepted: purity >= {p['purity']} over n >= {p['min_n']} accept lines; precision below is from test lines, which",
           f"took no part in proposing or accepting a rule. Split train/accept/test = {p['train']}/{p['accept']}/"
           f"{round(1 - p['train'] - p['accept'], 4)}, seed {p['seed']}.", "",
           "| codebook | lines | candidates (seen / tried on accept / passed / kept) | coverage | weighted test coverage | "
           "test precision (95%) | residual |", "|---|---:|---|---:|---:|---|---:|"]
    for b, c in d["classes"].items():
        k, t = c["candidates"], c["list_on_test"]
        ci = "-" if t["precision"] is None else f"{_pct(t['precision'])} ({_pct(t['low'])}-{_pct(t['high'])}), n={t['n']}"
        out.append(f"| {b} | {c['coverage']['of']} | {k['enumerated']} / {k['tested_on_accept']} / {k['passed']} / {k['kept']} | "
                   f"{_pct(c['coverage']['share'])} | {_pct(c['coverage']['test_weighted_share'])} | {ci} | {c['residual_lines']} |")
    for b, c in d["classes"].items():
        if not c["rules"]:
            continue
        out += ["", f"## {b}", "", "Test precision of the list by label: " + "; ".join(
            f"{lb} {v['right']}/{v['n']} ({_pct(v['low'])}-{_pct(v['high'])})" for lb, v in c["per_label_on_test"].items()) + "."]
        out += ["", "| label | if | accept | test | test low (all rules at once) | takes |", "|---|---|---|---|---:|---:|"]
        for r in c["rules"][:shown]:
            cond = " and ".join(f"{k}={v}" for k, v in r["terms"].items()).replace("|", "\\|")
            out.append(f"| {r['label']} | {cond} | {r['accept']['right']}/{r['accept']['n']} | {r['test']['right']}/{r['test']['n']} | "
                       f"{_pct(r['test_low_bonferroni'])} | {r['takes']} |")
        if len(c["rules"]) > shown:
            out.append(f"| ... {len(c['rules']) - shown} more in rules.json | | | | | |")
    return "\n".join(out) + "\n"
