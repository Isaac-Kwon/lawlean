# SPDX-License-Identifier: Apache-2.0
"""Score an existing sym IR run against the annotation store (docs/contracts/readings.md). No model is called.

Unit = a labelled clause: one span key (uid, start, end, text_sha256). The IR carries no text positions, so the norm slots
of each answered article are recomputed from the pinned text (`lawlean.corpus.slots`, the code that made the slots) and
located in the unit text. A label joins the slot whose clause overlaps its span in the same unit with the same text hash.
pids are never used. The labels are single-model silver and part of the reading table is a draft: a disagreement is a
review candidate and neither side counts as the truth. Pure functions over objects already read.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lawlean.annot import corpus, readings, readings_review, record
from lawlean.corpus import slots as slots_mod
from lawlean.corpus.ids import law_uid, make_uid
from lawlean.corpus.parse import parse_file
from lawlean.lean import propfm, quantity, transdefects
from lawlean.lean.symir import CORE_ROLES, SymError

CODES = {"K1": "kind_conflict", "P1": "polarity_conflict", "U1": "skipped_deontic", "F1": "factual_as_norm",
         "B1": "bearer_conflict", "N1": "text_number_not_in_ir", "N2": "ir_number_not_in_text"}
STRONG = ("K1", "P1", "U1", "F1")           # these put the unit on the rerun list
FIELDS = ("subject", "cond", "act", "exempt", "alt")
JOIN_RULE = ("same uid and text_sha256, and the label span overlaps the clause of a norm slot (slots recomputed by "
             "lawlean.corpus.slots from the pinned text); pids are not used; two or more overlapping slots = ambiguous, not scored")
NOTE = ("Disagreements are review candidates, not errors. The labels are single-model (silver) and rows of the reading "
        "table that are not decided are drafts, so neither the label side nor the IR side counts as the truth.")
PRIVATE_TYPES = {"private_person_or_business", "regulated_status_holder"}
PUBLIC_TYPES = {"state_or_public_body", "official_or_office_holder", "court"}
_MODAL_END = re.compile(r"(?:(?:아니|안)\s*(?:된다|되며|되고|됨)|못\s*(?:한다|하며|하고)|수\s*없\S*)\s*$")
_NEGATION = re.compile(r"아니|않|말아|못\s*하")
_NAME = re.compile(r"([^\s()∀∃¬∧∨→↔.,=≠{}\[\]@⊤⊥]+)\(")
_LITERAL = re.compile(r"\{([^{}]+)\}|@(?:span|age|value)\[([^\]]+)\]")


def text_negated(span_text: str) -> bool:
    """Whether the wording negates the act itself, beyond the modal ending (아니 된다, 못한다, 수 없다)."""
    return bool(_NEGATION.search(_MODAL_END.sub("", span_text.strip())))


# ── corpus side: articles and slot positions ─────────────────────────────────────────────────────────

def _nodes(lid: str, art: dict):
    def walk(node, parts):
        p = parts + [(node["kind"], node["num"], node["branch"])]
        yield make_uid(lid, p), node.get("text") or ""
        for c in node.get("children") or []:
            yield from walk(c, p)
    yield from walk(art, [])


def slot_spans(lid: str, art: dict, split: bool = False, provisos: bool = False) -> list[dict]:
    """The norm slots of one article, each with its unit uid, unit text and clause span [start, end) in that text."""
    nodes = list(_nodes(lid, art))
    out, at, cursor = [], 0, 0
    for s in slots_mod.article_slots(lid, art, split, provisos):
        found = None
        for i in range(at, len(nodes)):
            uid, text = nodes[i]
            pos = text.find(s["tail"], cursor if i == at else 0) if uid == s["unit"] else -1
            if pos >= 0:
                found = i, uid, text, pos
                break
        if found is None:
            out.append(dict(slot=s["slot"], uid=s["unit"], text=None, start=0, end=0))
            continue
        i, uid, text, pos = found
        end = pos + len(s["tail"])
        prev = cursor if i == at else 0
        start = 0
        if not s.get("item"):
            p = 0
            for sentence in slots_mod.sentences(text):
                b = text.find(sentence, p)
                if b < 0 or b >= end:
                    break
                start, p = b, b + len(sentence)
            start = max(start, prev)
        out.append(dict(slot=s["slot"], uid=uid, text=text, start=start, end=end))
        at, cursor = i, end
    return out


def _read_law(path: str) -> list[tuple[str, str, dict]]:
    doc = parse_file(Path(path))
    lid = str(doc["meta"].get("법령ID", "")).strip()
    out = []
    for art in doc.get("articles", []):
        out.append((make_uid(lid, [("article", art["num"], art["branch"])]), lid, art))
    return out


def read_articles(repo: Path, keys: set[str], workers: int = 1, progress=None) -> tuple[dict, list[Path]]:
    """{article key: [(law id, article node)]} of the given keys, and the law files read."""
    files = corpus.law_files(repo, {k.split(".", 1)[0] for k in keys}) if keys else []
    jobs = [str(f) for f in files]
    out: dict[str, list] = defaultdict(list)
    ex = ProcessPoolExecutor(max_workers=workers) if workers > 1 and len(jobs) > 1 else None
    try:
        for i, rows in enumerate(ex.map(_read_law, jobs, chunksize=4) if ex else map(_read_law, jobs), 1):
            for key, lid, art in rows:
                if key in keys:
                    out[key].append((lid, art))
            if progress:
                progress(i, len(jobs))
    finally:
        if ex:
            ex.shutdown()
    return dict(out), files


def load_answers(sym_dir: Path) -> dict[str, dict]:
    """key -> the last accepted row of each article of a sym run's answers.jsonl."""
    out: dict[str, dict] = {}
    with (Path(sym_dir) / "answers.jsonl").open(encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                r = json.loads(ln)
                if r.get("ok") and r.get("part") and r.get("key"):
                    out[r["key"]] = r
    return out


def index_article(row: dict, instances: list[tuple[str, dict]]) -> tuple[list[dict], bool]:
    """(slot entries with the IR norm or skip of each, usable). Unusable when no instance of the article has the slots
    the answer filled, or a norm names another unit (the segmentation or the text changed since the run)."""
    answered = [n for n in (row.get("answer") or {}).get("norms") or [] if isinstance(n, dict)]
    norms = {n.get("slot"): n for n in (row.get("part") or {}).get("norms") or []}
    out: list[dict] = []
    ok, matched = True, False
    split = slots_mod.split_for(n.get("slot") for n in answered)
    for lid, art in instances:
        spans = slot_spans(lid, art, split)
        if [s["slot"] for s in spans] != [n.get("slot") for n in answered]:
            continue
        matched = True
        for s, a in zip(spans, answered):
            norm = norms.get(s["slot"])
            if norm is not None and norm.get("src") and norm["src"] != s["uid"]:
                ok = False
            skip = a.get("skip")
            if s["text"] is None or (not skip and norm is None):
                ok = False
                continue
            out.append(dict(s, sha=corpus.text_sha256(s["text"]), norm=None if skip else norm, skip=skip))
    return out, ok and matched


# ── comparison ──────────────────────────────────────────────────────────────────────────────────

def load_actors(path: Path) -> dict[str, tuple[str, str]]:
    """term -> (match mode, private | authority | body) of vocab/actors.tsv."""
    out = {}
    header = None
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        cells = ln.split("\t")
        if header is None:
            header = cells
            continue
        r = dict(zip(header, cells))
        out[r["term"]] = (r["match"], r["class"])
    return out


def ir_bearer(subject: str, actors: dict) -> str:
    """private | public | '' (unknown, mixed, or a body that may be either) from the predicates of an IR subject."""
    got = set()
    for name in _NAME.findall(subject or ""):
        cls = actors.get(name, ("", ""))[1]
        if not cls:
            suffix = [t for t, (m, _) in actors.items() if m == "suffix" and name.endswith(t)]
            cls = actors[max(suffix, key=len)][1] if suffix else ""
        if cls:
            got.add({"private": "private", "authority": "public"}.get(cls, ""))
    return got.pop() if len(got) == 1 else ""


def _values(text: str) -> set[str]:
    return {json.dumps(quantity.canon(quantity.strip_bound(m.value)), ensure_ascii=False, sort_keys=True, default=str)
            for m in quantity.parse_text(text) if m.kind == "value"}


def ir_values(norm: dict) -> set[str]:
    out: set[str] = set()
    for f in FIELDS:
        text = str(norm.get(f) or "")
        for a, b in _LITERAL.findall(text):
            out |= _values(a or b)
        for name in _NAME.findall(_LITERAL.sub(" ", text)):
            if name in CORE_ROLES:
                continue
            for m in quantity.parse_name(name).values:
                if m.kind == "value":
                    out.add(json.dumps(quantity.canon(quantity.strip_bound(m.value)), ensure_ascii=False, sort_keys=True, default=str))
    return out


def _act_tree(norm: dict):
    try:
        return propfm.parse(norm.get("act"))
    except SymError:
        return None


def is_negated(norm: dict) -> bool:
    return bool(transdefects.negated_act("obligation", _act_tree(norm)))


def group_labels(records, table: readings.Table) -> dict[tuple, dict]:
    """span key -> the labelled clause: the first labellings, their rows, the combined reading."""
    spans: dict[tuple, list] = defaultdict(list)
    for r in records:
        spans[record.key_of(r)].append(r)
    out = {}
    for key, rs in spans.items():
        first = [r for r in rs if not r["lineage"]["source"].endswith("-second")]
        second = [r for r in rs if r not in first]
        if any(r["codebook"] == "hs2c-other" for r in first):       # the sub-kind refines `other`
            first = [r for r in first if readings.label_of(r) != ("hs2-cannot", "other")]
        if not first:
            continue
        rows = [table.get(*readings.label_of(r)) for r in first]
        missing = [readings.label_of(r) for r, row in zip(first, rows) if row is None]
        if missing:
            raise readings.TableError("labels without a row: " + ", ".join("/".join(m) for m in missing[:5]))
        got = sorted({x["reading"] for x in rows})
        reading = got[0] if len(got) == 1 else "conflict"
        other = {table.get(*readings.label_of(r))["reading"] for r in second if table.get(*readings.label_of(r))}
        held = table.review.get(key)
        if held and reading in readings_review.HELD_READINGS:
            if held["status"] == "needs_owner":                     # no expectation until decided
                reading = readings.NONE
            elif held["ir_kind"] == "prohibition":
                held = None
                rows = [dict(x, ir_kinds="prohibition", violated_by="yes", status="decided") for x in rows]
            else:
                held = None
        else:
            held = None
        out[key] = {
            "needs_owner": held is not None,
            "key": key, "span_text": first[0]["span_text"], "reading": reading, "rows": rows,
            "sentence_start": (first[0].get("sentence_span") or [0])[0],
            "labels": " ".join(sorted({"/".join(readings.label_of(r)) for r in first})),
            "copied": all(r["lineage"].get("copied_from") for r in first),
            "function": next((r["facets"].get("function") for r in first if r["facets"].get("function")), None),
            "bearer_type": next((r["facets"]["bearer"].get("type") for r in first if r["facets"].get("bearer")), ""),
            "tiers": sorted({r["tier"] for r in first}),
            "second_differs": bool(other) and bool(other - set(got)),
            "depends": sorted({d for x in rows for d in x["depends_on"].split("|") if d}),
        }
    return out


def compare(clause: dict, entry: dict, unit_text: str, actors: dict) -> dict:
    """One labelled head clause against the IR norm or skip slot it joins."""
    rows, reading = clause["rows"], clause["reading"]
    allowed = {k for x in rows for k in x["ir_kinds"].split("|")}
    norm, codes, detail = entry["norm"], [], []
    outcome = f"skip:{entry['skip']}" if norm is None else str(norm.get("kind", ""))
    agree_skip = norm is None and reading == "factual"
    if not agree_skip and outcome not in allowed:
        if reading == "factual":
            codes.append("F1")
        elif norm is None and reading in readings.DEONTIC:
            codes.append("U1")
        else:
            codes.append("K1")
        detail.append(f"{codes[-1]}: label {reading} expects {'|'.join(sorted(allowed))}, IR has {outcome}")
    out = {"ir": outcome, "polarity": "not_compared", "bearer": "not_compared", "number": "not_compared", "td6": "",
           "codes": codes, "detail": detail}
    if norm is None:
        return out
    neg, expected = is_negated(norm), text_negated(clause["span_text"])
    by_text = {x["act_polarity"] for x in rows} == {"text"}
    if by_text and _act_tree(norm) is not None:
        out["polarity"] = "agree" if neg == expected else "disagree"
        if neg != expected:
            codes.append("P1")
            detail.append(f"P1: wording {'negates' if expected else 'does not negate'} the act, IR act is {'negated' if neg else 'positive'}")
    if norm.get("kind") in transdefects.DUTY and neg:
        out["td6"] = "undetermined" if not by_text else ("refuted" if expected else "confirmed")
    label_side = "private" if clause["bearer_type"] in PRIVATE_TYPES else "public" if clause["bearer_type"] in PUBLIC_TYPES else ""
    ir_side = ir_bearer(norm.get("subject", ""), actors)
    if label_side and ir_side:
        out["bearer"] = "agree" if label_side == ir_side else "disagree"
        if label_side != ir_side:
            codes.append("B1")
            detail.append(f"B1: label bearer {clause['bearer_type']}, IR subject is {ir_side}")
    in_ir, in_clause, in_unit = ir_values(norm), _values(unit_text[entry["start"]:entry["end"]]), _values(unit_text)
    if in_ir or in_clause:
        out["number"] = "agree"
        for code, extra in (("N1", in_clause - in_ir), ("N2", in_ir - in_unit)):
            if extra:
                out["number"] = "disagree"
                codes.append(code)
                detail.append(f"{code}: {' '.join(sorted(extra))}")
    return out


def score(records, table: readings.Table, answers: dict[str, dict], articles: dict, actors: dict, progress=None) -> dict:
    """{'clauses': one row per labelled clause, 'td6_flags': TD6 flags over all joined-run norms}."""
    clauses = group_labels(records, table)
    index: dict[str, tuple[list, bool]] = {}
    td6_flags = 0
    for key, row in answers.items():
        index[key] = index_article(row, articles.get(key, []))
        td6_flags += sum(1 for n in (row.get("part") or {}).get("norms") or []
                         if n.get("kind") in transdefects.DUTY and is_negated(n))
    out = []
    for i, (skey, c) in enumerate(sorted(clauses.items()), 1):
        uid, start, end, sha = skey
        parts = uid.split(".")
        art = ".".join(parts[:2])
        row = {"uid": uid, "start": start, "end": end, "article": art, "span_text": c["span_text"], "reading": c["reading"],
               "labels": c["labels"], "tier": " ".join(c["tiers"]), "group": "copied" if c["copied"] else "independent",
               "second_differs": int(c["second_differs"]), "depends_on": " ".join(c["depends"]), "join": "none",
               "join_reason": "", "slot": "", "status": "not_joined", "ir": "", "polarity": "", "bearer": "", "number": "",
               "td6": "", "codes": "", "detail": "", "table": ""}
        out.append(row)
        if progress and (i % 2000 == 0 or i == len(clauses)):
            progress(i, len(clauses))
        if len(parts) < 2 or not parts[1].startswith("A"):
            row["join_reason"] = "not_in_an_article"
            continue
        if art not in index:
            row["join_reason"] = "article_not_answered"
            continue
        entries, usable = index[art]
        if not usable:
            row["join_reason"] = "slots_changed"
            continue
        texts = {t for lid, node in articles[art] for u, t in _nodes(lid, node) if u == uid}
        text = next((t for t in texts if corpus.text_sha256(t) == sha), None)
        if text is None:
            row["join_reason"] = "text_changed"
            continue
        cand = [e for e in entries if e["uid"] == uid and e["sha"] == sha and e["start"] < end and start < e["end"]]
        if not cand:
            proviso = text[c["sentence_start"]:].lstrip().startswith(("다만", "단,"))
            # "다음 각 호의 …": the slots, and so the norms, sit on the list items, not on the lead-in sentence
            listed = any(e["uid"].startswith(uid + ".") for e in entries) and "다음 각 " in text[c["sentence_start"]:end]
            row["join_reason"] = "proviso" if proviso else "norms_in_list_items" if listed else "no_slot"
            continue
        if len(cand) > 1:
            row.update(join="several", status="ambiguous", slot=" ".join(e["slot"] for e in cand))
            continue
        e = cand[0]
        row["slot"] = e["slot"]
        if e["norm"] is None:
            row["join_reason"] = f"skip:{e['skip']}"
        else:
            row["join"] = "one"
        head = c["function"] in (None, "rule") and not text[min(end, e["end"]):e["end"]].strip(" .,·")
        if not head:
            row["status"] = "inner"           # the label is not the predicate that makes the slot's norm
        elif c["needs_owner"]:
            row["status"] = "needs_owner"     # on the review list and not decided
        elif c["reading"] == readings.NONE:
            row["status"] = "no_reading"
        elif c["reading"] == "conflict":
            row["status"] = "label_conflict"
        elif not table.usable(c["rows"]):
            row["status"] = "draft_row"       # the caller did not ask for draft rows
        else:
            row["table"] = "decided" if all(x["status"] == "decided" for x in c["rows"]) else "draft"
            res = compare(c, e, text, actors)
            row.update({k: res[k] for k in ("ir", "polarity", "bearer", "number", "td6")},
                       status="scored", codes=" ".join(res["codes"]), detail="; ".join(res["detail"]))
    return {"clauses": out, "td6_flags": td6_flags}


# ── tables ──────────────────────────────────────────────────────────────────────────────────────

GROUPS = ("independent", "copied")


def confusion(clauses: list[dict]) -> list[dict]:
    """reading x IR outcome over the scored clauses, independent and copied labels apart."""
    n: dict[tuple, Counter] = defaultdict(Counter)
    drafted: set[tuple] = set()
    for r in clauses:
        if r["status"] == "scored":
            n[r["reading"], r["ir"]][r["group"]] += 1
            if r["table"] != "decided":
                drafted.add((r["reading"], r["ir"]))
    return [{"reading": k[0], "ir": k[1], "independent": v["independent"], "copied": v["copied"],
             "table": "draft" if k in drafted else "decided"}
            for k, v in sorted(n.items())]


def rerun(clauses: list[dict]) -> list[dict]:
    """Units with a strong code, one row per unit, with the reason."""
    by: dict[str, list] = defaultdict(list)
    for r in clauses:
        if any(c in STRONG for c in r["codes"].split()):
            by[r["uid"]].append(r)
    return [{"uid": u, "article": rs[0]["article"],
             "codes": " ".join(sorted({c for r in rs for c in r["codes"].split() if c in STRONG})),
             "reason": " | ".join(f"{r['slot']} {r['span_text']}: {r['detail']}" for r in rs),
             "depends_on": " ".join(sorted({d for r in rs for d in r["depends_on"].split()})),
             "independent": sum(r["group"] == "independent" for r in rs)} for u, rs in sorted(by.items())]


def summarise(res: dict) -> dict:
    cl = res["clauses"]
    used = {r["table"] for r in cl if r["status"] == "scored"}
    out = {"note": NOTE, "join_rule": JOIN_RULE, "table_status": " and ".join(sorted(used)) or "none used",
           "rows_not_compared": {k: sum(r["status"] == k for r in cl) for k in ("draft_row", "needs_owner")},
           "clauses": len(cl),
           "tiers": dict(Counter(r["tier"] for r in cl)), "second_labelling_differs": sum(r["second_differs"] for r in cl)}
    for g in GROUPS:
        rs = [r for r in cl if r["group"] == g]
        scored = [r for r in rs if r["status"] == "scored"]
        out[g] = {
            "clauses": len(rs),
            "join": {j: sum(r["join"] == j for r in rs) for j in ("none", "one", "several")},
            "no_norm_reasons": dict(sorted(Counter(r["join_reason"] for r in rs if r["join"] == "none").items())),
            "status": dict(sorted(Counter(r["status"] for r in rs).items())),
            "scored": len(scored),
            "agreement": {d: dict(Counter(r[d] for r in scored)) for d in ("polarity", "bearer", "number")},
            "codes": {f"{k} {v}": sum(k in r["codes"].split() for r in scored) for k, v in CODES.items()},
            "codes_on_open_decisions": sum(bool(r["codes"] and r["depends_on"]) for r in scored),
        }
    td = Counter(r["td6"] for r in cl if r["td6"])
    judged = td["confirmed"] + td["refuted"]
    out["td6"] = {"flags_in_run": res["td6_flags"], "joined": sum(td.values()), "confirmed": td["confirmed"],
                  "refuted": td["refuted"], "undetermined": td["undetermined"],
                  "precision": round(td["confirmed"] / judged, 3) if judged else None}
    return out


def summary_md(s: dict) -> str:
    out = ["# IR scored against labels", "", s["note"], "", f"Reading table rows used: {s['table_status']}. Join: {s['join_rule']}.", "",
           f"Not compared: {s['rows_not_compared']['draft_row']} clauses on draft rows (ask with --drafts), "
           f"{s['rows_not_compared']['needs_owner']} on the review list and not decided.", "",
           f"Labelled clauses: {s['clauses']} (tiers {s['tiers']}); second labelling gives another reading on {s['second_labelling_differs']}.", ""]
    for g in GROUPS:
        v = s[g]
        out += [f"## {g} labels", "", f"- clauses {v['clauses']}; join {v['join']}", f"- no norm: {v['no_norm_reasons']}",
                f"- status {v['status']}", f"- agreement {v['agreement']}", f"- codes {v['codes']}",
                f"- disagreements on clauses that hang on an open decision: {v['codes_on_open_decisions']}", ""]
    out += ["## TD6 (negated act under an obligation or prohibition)", "", f"{s['td6']}", ""]
    return "\n".join(out)
