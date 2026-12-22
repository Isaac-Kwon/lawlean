# SPDX-License-Identifier: Apache-2.0
"""XK6 step 1 and XK9: the numeric anchor check and the translation status per unit.

Unit = an article, the key of one sym answer (`answers.jsonl` row `key`). Per unit:

* text side: the typed values `quantity.parse_text` finds in the text of every unit of the article (title left out);
* IR/Lean side: the typed values the emitter makes from number-bearing symbol names (`Emitter.quses`, status typed)
  and the values in the formula literals of the accepted norms, sanctions and deemings whose `src` lies in the article.
  What the emitter keeps as a name (ordinal, index, unparsed) is counted apart (`kept`), it is not a value.

Values meet when their canonical form (`quantity.canon` of the value without its comparison word) is equal;
`rel`, `base` and `anchor` are metadata and never take part. `text_only` = in the text, not in the IR/Lean;
`ir_only` = in the IR/Lean, not in the text. Both are review candidates: a translation may state a number
differently (a defined term, a cited article) and a reading may legitimately differ.

Status per unit (first that applies): `skipped(kind)` when the accepted answer holds only skip slots (kinds joined
with +); `unsplit` when the unit has no accepted answer, or one without norms and without skip slots;
`typed` when a typed quantity is used in the unit; `opaque` when a norm uses an open-texture symbol (kind `ot`) and
no typed quantity; else `structural_only`. `coverage` = both / (both + text_only), empty without text values.

Pure functions over rows already read; the stage wrapper is `scripts/quantity_anchor.py`.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.lean import quantity as QT
from lawlean.leangen.typed import TypedEmitter
from lawlean.lean.symir import SymError

FIELDS = ("vocab", "norms", "sanctions", "deemings")
_SKIP_KEYS = {"id", "src", "slot", "kind", "law", "source"}
STATUSES = ("typed", "opaque", "structural_only", "unsplit", "skipped")


def article_of(uid: str) -> str:
    return ".".join((uid or "").split(".")[:2])


def keys_of(values) -> dict:
    """{canonical key without comparison word: value type} of typed values (a frequency also gives its period and count)."""
    out = {}
    for v in values:
        b = QT.strip_bound(v)
        if b["t"] == "ref":
            continue
        out[QT.canon(b)] = b["t"]
        if b["t"] == "freq":
            out[QT.canon(b["per"])] = "period"
            out[QT.canon({"t": "count", "n": b["n"], "unit": "회"})] = "count"
    return out


def text_values(text: str) -> list[dict]:
    text = re.sub(r"\([⺀-鿿豈-﫿·ㆍ, ]+\)", "", text)
    return [m.value for m in QT.parse_text(text) if m.kind == "value"]


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in _SKIP_KEYS:
                yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


def load_state(sym_dir: Path, nodes: dict[str, dict]) -> tuple[dict, dict, list]:
    """(group docs, accepted answer per key, all keys in plan order). The last accepted row of a key wins; rows are
    grouped by the parent law of `nodes` (law uid → row of law_nodes.csv) as the sym run groups them."""
    state: dict[str, dict] = defaultdict(lambda: {f: [] for f in FIELDS})
    accepted: dict[str, dict] = {}
    keys: list[str] = []
    seen = set()
    with (sym_dir / "answers.jsonl").open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            k = r.get("key")
            if k and k not in seen:
                seen.add(k)
                keys.append(k)
            if r.get("ok") and r.get("part") and k not in accepted:
                accepted[k] = r
                st = state[nodes.get(r["law"], {}).get("parent") or r["law"]]
                for f in FIELDS:
                    st[f] += r["part"][f]
    docs = {g: {"law": g, "name": "sym run", **st} for g, st in state.items() if st["norms"] or st["sanctions"]}
    return docs, accepted, keys


def ir_side(group: str, doc: dict, texts: dict[str, str] | None = None) -> dict:
    """Per article of one group: typed values, kept names, open-texture use, the `agree` decisions of the typed emitter.

    `texts` maps unit id to statute text; without it the emitter cannot compare a name with its text and `agree` is empty.
    {'error': ...} when the group does not emit."""
    try:
        em = TypedEmitter(doc, allow_dangling=True, autofix=True, laws=lambda name: None, texts=texts or {})
        em.emit()
    except (SymError, KeyError, TypeError, ValueError, RecursionError) as e:
        return {"error": f"{type(e).__name__}: {e}"[:200]}
    vals: dict[str, list] = defaultdict(list)
    kept: Counter = Counter()
    for u in em.quses:
        art = article_of(u.get("src") or "")
        if u["status"] == "typed":
            vals[art] += [v for v in u.get("values") or [] if v["t"] != "ref"]
        else:
            kept[art] += 1
    for k in ("norms", "sanctions", "deemings"):
        for item in doc.get(k) or []:
            for s in _strings(item):
                vals[article_of(item.get("src") or "")] += text_values(s)
    owner_src = {}
    for k in ("norms", "sanctions", "deemings"):         # `uses` names an owner by the id as written in the answer
        for item in doc.get(k) or []:
            owner_src[item.get("id")] = item.get("src") or ""
    ot: set = set()
    for s, owners in em.uses.items():
        if em.vocab.get(s, {}).get("kind") == "ot":
            ot |= {article_of(owner_src[o]) for o in owners if o in owner_src}
    typed = Counter(article_of(u.get("src") or "") for u in em.quses if u["status"] == "typed")
    agree: dict[str, Counter] = defaultdict(Counter)
    for u in em.quses:
        if u.get("agree"):
            agree[article_of(u.get("src") or "")][u["agree"]] += 1
    return {"values": dict(vals), "kept": dict(kept), "ot": ot, "typed": dict(typed),
            "agree": {a: dict(c) for a, c in agree.items()}}


def skip_kinds(answer: dict) -> list[str]:
    return sorted({n["skip"] for n in (answer or {}).get("norms") or [] if isinstance(n, dict) and n.get("skip")})


def audit(sym_dir: Path, units_path: Path, nodes_path: Path | None, progress=lambda *a, **k: None) -> dict:
    """{'units': [row], 'errors': {group: message}}; a row per answered article with numbers and status."""
    nodes = {}
    if nodes_path and nodes_path.exists():
        with nodes_path.open(encoding="utf-8-sig") as fh:
            nodes = {r["id"]: r for r in csv.DictReader(fh)}
    progress("answers")
    docs, accepted, keys = load_state(sym_dir, nodes)
    wanted = set(keys)
    texts: dict[str, list[str]] = defaultdict(list)
    unit_texts: dict[str, str] = {}
    progress("texts", 0, len(wanted))
    with units_path.open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            a = article_of(r["uid"])
            if a in wanted and not r.get("deleted") and r.get("text"):
                texts[a].append(r["text"])
                unit_texts[r["uid"]] = r["text"]
    ir: dict[str, dict] = {}
    errors = {}
    for i, (g, doc) in enumerate(sorted(docs.items()), 1):
        progress("emit", i, len(docs))
        res = ir_side(g, doc, unit_texts)
        if "error" in res:
            errors[g] = res["error"]
            continue
        for a, v in res["values"].items():
            ir.setdefault(a, {"values": [], "kept": 0, "typed": 0, "ot": False})["values"] += v
        for part in ("kept", "typed"):
            for a, n in res[part].items():
                ir.setdefault(a, {"values": [], "kept": 0, "typed": 0, "ot": False})[part] += n
        for a in res["ot"]:
            ir.setdefault(a, {"values": [], "kept": 0, "typed": 0, "ot": False})["ot"] = True
    rows = []
    for n, k in enumerate(keys, 1):
        progress("units", n, len(keys))
        row = unit_row(k, accepted.get(k), texts.get(k, []), ir.get(k))
        rows.append(row)
    return {"units": rows, "errors": errors}


def unit_row(key: str, acc: dict | None, texts: list[str], ir: dict | None) -> dict:
    tv = keys_of(v for t in texts for v in text_values(t))
    iv = keys_of((ir or {}).get("values", []))
    both, t_only, i_only = tv.keys() & iv.keys(), tv.keys() - iv.keys(), iv.keys() - tv.keys()
    answer = (acc or {}).get("answer") or {}
    norms = [n for n in (acc or {}).get("part", {}).get("norms", [])] if acc else []
    skips = skip_kinds(answer)
    if acc is None or (not norms and not skips):
        status, kind = "unsplit", ""
    elif not norms:
        status, kind = "skipped", "+".join(skips)
    elif (ir or {}).get("typed"):
        status, kind = "typed", ""
    elif (ir or {}).get("ot"):
        status, kind = "opaque", ""
    else:
        status, kind = "structural_only", ""
    return {"unit": key, "law": key.split(".")[0], "status": status, "skip_kind": kind,
            "norms": len(norms), "skips": ",".join(skips),
            "text_numbers": len(tv), "ir_numbers": len(iv), "both": len(both), "text_only": len(t_only),
            "ir_only": len(i_only), "kept_names": (ir or {}).get("kept", 0),
            "coverage": f"{len(both) / (len(both) + len(t_only)):.3f}" if tv else "",
            "text_only_values": "; ".join(sorted(_name(tv[k], k) for k in t_only)),
            "ir_only_values": "; ".join(sorted(_name(iv[k], k) for k in i_only))}


def _name(t: str, canon) -> str:
    """Short readable form of a canonical key (type and numbers; no Korean)."""
    return t + ":" + ",".join(str(x) for x in canon[1:] if x not in (None, 0, ""))


def law_rows(units: list[dict]) -> list[dict]:
    by = defaultdict(list)
    for u in units:
        by[u["law"]].append(u)
    out = []
    for law, us in sorted(by.items()):
        c = Counter(u["status"] for u in us)
        t = sum(u["text_numbers"] for u in us)
        b = sum(u["both"] for u in us)
        out.append({"law": law, "units": len(us), **{s: c.get(s, 0) for s in STATUSES},
                    "text_numbers": t, "ir_numbers": sum(u["ir_numbers"] for u in us), "both": b,
                    "text_only": sum(u["text_only"] for u in us), "ir_only": sum(u["ir_only"] for u in us),
                    "units_with_numbers": sum(1 for u in us if u["text_numbers"]),
                    "units_fully_anchored": sum(1 for u in us if u["text_numbers"] and not u["text_only"] and not u["ir_only"]),
                    "coverage": f"{b / t:.3f}" if t else ""})
    return out


def status_rows(units: list[dict]) -> list[dict]:
    """Counts by status (and skip kind), also split by numeric anchor coverage: units with text numbers fully, partly or not covered."""
    c: Counter = Counter()
    for u in units:
        label = u["status"] + (f"({u['skip_kind']})" if u["skip_kind"] else "")
        cov = "no_numbers" if not u["text_numbers"] else "full" if not u["text_only"] else "none" if not u["both"] else "partial"
        c[(label, cov)] += 1
    return [{"status": s, "numeric_anchor": cv, "units": n} for (s, cv), n in sorted(c.items())]
