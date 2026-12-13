# SPDX-License-Identifier: Apache-2.0
"""Measurements behind the Q3.2 decision records in docs/adr/."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from typing import Iterable

# ---------------------------------------------------------------- ADR 0001: terms used without a local definition
_SUFFIXES = {"", "은", "는", "이", "가", "을", "를", "의", "에", "에서", "에게", "으로", "로", "와", "과", "도", "만", "나",
             "이나", "란", "이란", "등", "등의", "등을", "등은", "등이", "등에", "까지", "부터", "보다", "인", "들", "들의",
             "들이", "들은", "들을", "에는", "에서는", "으로서", "로서", "으로써", "로써", "에게는", "에의", "이라", "라"}
_WORD = re.compile(r"[0-9A-Za-z가-힣ㆍ·]+")
_IMPORT = re.compile(r"(?:」|같은\s*법)[^.]{0,45}?(?:에\s*따른|에\s*의한|에서\s*정(?:한|하는)|의\s*규정에\s*의한|의)\s*$")


def normalize_definition(text: str) -> str:
    """The part after 란/이란, without spaces and punctuation: two laws 'agree' when this is equal."""
    m = re.search(r"란\s(.*)", text or "", re.S)
    return re.sub(r"[\W_]+", "", m.group(1) if m else (text or ""))


def family(title: str) -> str:
    """The statute a decree or rule belongs to, by title: its definitions are read as local."""
    return re.sub(r"\s*(시행령|시행규칙)$", "", title).replace(" ", "")


def find_terms(text: str, terms: set[str]) -> Iterable[tuple[str, int]]:
    for m in _WORD.finditer(text):
        w = m.group(0)
        for n in range(len(w), 1, -1):
            if w[:n] in terms and w[n:] in _SUFFIXES:
                yield w[:n], m.start()
                break


def outside_terms(texts: Iterable[tuple[str, str, str]], definitions: dict[str, dict[str, set[str]]],
                  families: dict[str, str]) -> tuple[Counter, Counter]:
    """texts: (uid, law uid, text). definitions: term -> family -> normalized definitions.
    Returns counts over (family, term) pairs, and the number of families using each term bare."""
    terms = set(definitions)
    used: dict[tuple[str, str], bool] = {}      # -> cited with another law at least once
    for _uid, law, text in texts:
        fam = families.get(law)
        if fam is None:
            continue
        for term, pos in find_terms(text, terms):
            imported = bool(_IMPORT.search(text[max(0, pos - 60):pos]))
            used[fam, term] = used.get((fam, term), False) or imported
    stats: Counter = Counter()
    bare: Counter = Counter()
    for (fam, term), imported in used.items():
        by_family = definitions[term]
        if fam in by_family:
            stats["pairs_defined_locally"] += 1
            continue
        stats["pairs_not_defined_locally"] += 1
        if imported:
            stats["pairs_not_local_cited_with_a_law"] += 1
            continue
        stats["pairs_not_local_bare"] += 1
        bare[term] += 1
        texts_elsewhere = set().union(*by_family.values())
        stats["bare_one_definition_elsewhere" if len(texts_elsewhere) == 1 else "bare_several_definitions_elsewhere"] += 1
    return stats, bare


# ---------------------------------------------------------------- ADR 0002: formula strings vs typed JSON
def to_json(node):
    """symir AST (nested tuples) -> typed JSON object."""
    op = node[0]
    if op in ("∀", "∃"):
        return {"op": {"∀": "forall", "∃": "exists"}[op], "vars": list(node[1]), "body": to_json(node[2])}
    if op in ("∧", "∨"):
        name, args = {"∧": "and", "∨": "or"}[op], []
        for a in node[1]:
            j = to_json(a)
            args += j["args"] if j.get("op") == name else [j]
        return {"op": name, "args": args}
    if op in ("→", "↔"):
        return {"op": {"→": "imp", "↔": "iff"}[op], "args": [to_json(node[1]), to_json(node[2])]}
    if op == "¬":
        return {"op": "not", "body": to_json(node[1])}
    if op in ("⊤", "⊥"):
        return {"op": "true" if op == "⊤" else "false"}
    if op == "atom":
        return {"pred": node[1], "args": list(node[2])}
    if op == "eq":
        return {"op": "eq" if node[1] == "=" else "ne", "args": [node[2], node[3]]}
    if op == "ref":
        return {"op": node[1], "norm": node[2], "args": list(node[3])}
    return {"op": op, "note": node[1]}            # parser repair marker


def formula_strings(doc: dict) -> Iterable[str]:
    for v in doc.get("vocab", []):
        if isinstance(v.get("def"), str):
            yield v["def"]
    for n in doc.get("norms", []):
        for k in ("subject", "cond", "act", "exempt", "alt"):
            if isinstance(n.get(k), str):
                yield n[k]
    for s in doc.get("sanctions", []):
        for k in ("subject", "trigger"):
            if isinstance(s.get(k), str):
                yield s[k]
    for d in doc.get("deemings", []):
        if isinstance(d.get("who"), str):
            yield d["who"]


def format_sizes(formulas: list[str], parse) -> dict:
    """Characters, pretty-printed lines and atoms of the same formulas in both forms."""
    out = Counter()
    for f in formulas:
        tree = parse(f)
        obj = to_json(tree)
        compact = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        out["formulas"] += 1
        out["string_chars"] += len(json.dumps(f, ensure_ascii=False))
        out["json_chars"] += len(compact)
        out["json_pretty_lines"] += json.dumps(obj, ensure_ascii=False, indent=1).count("\n") + 1
        out["atoms"] += compact.count('"pred":')
        out["with_and"] += "∧" in f
        out["with_nesting"] += f.count("(") - compact.count('"pred":') > 0
    return dict(out)


# ---------------------------------------------------------------- ADR 0003: segmentation granularity
_CONTENT = ("NNG", "NNP", "NNB", "NR", "XR", "SL", "SN", "XPN", "XSN", "VV", "VA", "XSV", "XSA")


def granularity(spans: list[tuple[str, str]], tokenize) -> dict:
    """spans: (particle-stripped phrase, its head word). Vocabulary size at three granularities."""
    phrase: Counter = Counter()
    head: Counter = Counter()
    morph: Counter = Counter()
    split_heads: Counter = Counter()
    for p, h in spans:
        phrase[p] += 1
        head[h] += 1
        parts = [t.form for t in tokenize(h) if t.tag.split("-")[0] in _CONTENT]
        morph.update(parts)
        if len(parts) > 1:
            split_heads[h] += 1
    res = {}
    for name, c in (("phrase", phrase), ("head", head), ("stem", morph)):
        res[name] = {"tokens": sum(c.values()), "types": len(c), "singletons": sum(1 for v in c.values() if v == 1)}
    res["head_types_split_by_stemming"] = len(split_heads)
    res["split_examples"] = [w for w, _ in split_heads.most_common(8)]
    return res


def definitions_table(terms_rows: Iterable[dict], families: dict[str, str]) -> dict[str, dict[str, set[str]]]:
    """term -> family -> normalized definition texts, from stage-02 terms.jsonl ("X"란 definitions only)."""
    out: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for t in terms_rows:
        term = t.get("term", "")
        if t.get("form") == "main" and t.get("law_uid") in families and len(term) >= 2 and " " not in term:
            out[term][families[t["law_uid"]]].add(normalize_definition(t.get("definition_text")))
    return out
