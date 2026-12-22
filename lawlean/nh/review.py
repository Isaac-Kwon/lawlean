# SPDX-License-Identifier: Apache-2.0
"""FR2/FR3: NOTES validation for a run and the review record (`review.jsonl`, `review_sheet.md`).

One record per article of the units listing (plus one per 부칙 section the NOTES name): the statute text of
the article's units, FN3 coverage per unit, and what the NOTES say, by schema subsection: reading, assumptions,
alternatives (with the FN5 relation rows joined by Lean name), open questions, precedent hooks, review
candidates. `provenance` is `schema` (the NOTES section followed the schema), `best_effort` (read from a
free-form file by `notes_free`), `mixed`, or `none` (no note mentions the article). Findings are review
candidates for a reader, not errors of the model: legal discretion and interpretation may make them valid.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from lawlean.nh import coverage as cov, notes_free, notes_schema as ns  # noqa: F401 (notes_free: FreeItem in signatures)
from lawlean.nh.notes_schema import LeanIndex, article_key

SCHEMA, BEST, MIXED, NONE = "schema", "best_effort", "mixed", "none"
CASE_RE = re.compile(r"(\d{2,4}(?:헌[가-힣]|[다도두누마카나])\d{1,6})")


# ---------------------------------------------------------------- inputs

def find_notes(run: Path) -> list[Path]:
    """NOTES.md and NOTES_<Module>.md files directly in the run directory (a Lake project: its root)."""
    return sorted(p for p in Path(run).glob("NOTES*.md") if re.fullmatch(r"NOTES(_[^/\\]+)?\.md", p.name))


def load_rows(path: Path, articles: tuple[int, int] | None = None) -> list[dict]:
    """Units of a listing, undeleted, in listing order, with `key` (article key) and `unit` (parsed id)."""
    rows = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        k = cov.parse_uid(r["unit_id"])
        if not k or r.get("deleted"):
            continue
        if articles and not (articles[0] <= k[0] <= articles[1]):
            continue
        r["key"] = article_key(k[0], k[1])
        r["unit"] = k
        rows.append(r)
    return rows


def expected_articles(rows: list[dict]) -> list[str]:
    """Article keys the NOTES must cover: articles of the listing that carry text or paragraphs."""
    return [r["key"] for r in rows if r["kind"] == "article" and ((r.get("text") or "").strip() or r.get("children"))]


def unit_prefix(rows: list[dict]) -> str:
    return rows[0]["unit_id"].split(".", 1)[0] if rows else ""


# ---------------------------------------------------------------- notes-check

def check_notes(files: list[Path], index: LeanIndex | None, expected: list[str] | None, names_of: dict | None = None) -> dict:
    """Validate every NOTES file. Schema files get the full check; others are reported as `not_schema`."""
    docs, per_file, issues = [], [], []
    for f in files:
        label = (names_of or {}).get(str(f), f.name)
        text = f.read_text(encoding="utf-8")
        if ns.looks_like_schema(text):
            d = ns.parse(text, label)
            docs.append(d)
            per_file.append({"file": label, "mode": "schema", "sections": len(d.sections)})
        else:
            per_file.append({"file": label, "mode": "free_form", "sections": 0})
            issues.append(ns.issue("error", "not_schema", label, 1, "no `## 제N조` section with the schema subsections (free-form file; "
                                   "`review` reads it best-effort)"))
    keys = {d.file: {s.key for s in d.sections} for d in docs}
    for d in docs:
        elsewhere = set().union(*(v for f, v in keys.items() if f != d.file)) if len(docs) > 1 else set()
        issues += ns.validate(d, index, None, elsewhere)
    if docs and expected is not None:
        have = set().union(*keys.values())
        for k in expected:
            if k not in have:
                issues.append(ns.issue("error", "missing_article", docs[0].file if len(docs) == 1 else "", 0, f"no section for {k}", k))
        dup: dict[str, list[str]] = {}
        for f, ks in keys.items():
            for k in ks:
                dup.setdefault(k, []).append(f)
        for k, fs in dup.items():
            if len(fs) > 1:
                issues.append(ns.issue("warn", "article_in_several_files", ", ".join(fs), 0, f"{k} has a section in several files", k))
    summ = ns.summarise(issues)
    summ.update({"files": len(files), "schema_files": len(docs), "articles_expected": len(expected) if expected is not None else None,
                 "articles_with_section": len(set().union(*keys.values())) if keys else 0})
    return {"files": per_file, "summary": summ, "issues": issues}


def issues_tsv(issues: list[dict]) -> str:
    head = "severity\tcode\tfile\tline\tarticle\tmessage\n"
    return head + "".join(f"{i['severity']}\t{i['code']}\t{i['file']}\t{i['line']}\t{i['article']}\t{i['message']}\n" for i in issues)


# ---------------------------------------------------------------- relations

def _name_eq(a: str, b: str) -> bool:
    return bool(a) and bool(b) and (a == b or a.endswith("." + b) or b.endswith("." + a))


def _row(r: dict) -> dict:
    return {k: r.get(k) for k in ("kind", "theorem", "from", "to", "file", "line", "statement")}


def relations_for_names(rels: list[dict], names: list[str]) -> list[dict]:
    out = []
    for r in rels:
        if any(_name_eq(n, r.get("theorem", "")) or _name_eq(n, r.get("from", "")) or _name_eq(n, r.get("to", "")) for n in names):
            out.append(_row(r))
    return out


def relations_for_key(rels: list[dict], key: str) -> list[dict]:
    out = []
    for r in rels:
        for u in (r.get("from_units") or []) + (r.get("to_units") or []):
            k = cov.parse_uid(u)
            if k and article_key(k[0], k[1]) == key:
                out.append(_row(r))
                break
    return out


# ---------------------------------------------------------------- records

def _empty(key: str, label: str, uid: str, kind: str) -> dict:
    return {"unit_id": uid, "key": key, "kind": kind, "label": label, "text": "", "units": [], "coverage": {},
            "reading": [], "assumptions": [], "alternatives": [], "open_questions": [], "precedent_hooks": [],
            "review_candidates": [], "relations": [], "notes_files": [], "provenance": NONE, "_prov": set()}


def _note(item_json: dict, prov: str) -> dict:
    return {**item_json, "provenance": prov}


def _hook(it: dict, prov: str) -> dict:
    h = ns.hook_fields(it["text"])
    return {**it, "status": h["status"], "source": h["source"], "provenance": prov}


def _coverage_summary(rows: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for r in rows:
        s = (r.get("coverage") or {}).get("status")
        if s:
            counts[s] = counts.get(s, 0) + 1
    if not counts:
        return {}
    if set(counts) == {"covered"}:
        status = "covered"
    elif set(counts) == {"missing"}:
        status = "missing"
    elif "missing" in counts or "likely" in counts:
        status = "partial" if "covered" in counts else ("likely" if "missing" not in counts else "partial")
    else:
        status = "covered"
    return {"status": status, "units": counts}


def build(rows: list[dict], schema_docs: list[ns.Doc], free: list[tuple[str, list[notes_free.FreeItem]]],
          coverage_rows: list[dict], rels: list[dict]) -> tuple[list[dict], dict]:
    prefix = unit_prefix(rows)
    cov_by = {c["unit_id"]: c for c in coverage_rows}
    recs: dict[str, dict] = {}
    order: list[str] = []
    for r in rows:
        k = r["key"]
        if r["kind"] == "article":
            rec = recs.setdefault(k, _empty(k, r.get("label_ko") or r.get("label") or "", r["unit_id"], "article"))
            rec["text"] = r.get("text") or ""
            rec["title"] = r.get("title") or ""
            if k not in order:
                order.append(k)
        elif k not in recs:                        # a paragraph listed before its article (should not happen)
            recs[k] = _empty(k, "", f"{prefix}.{k}", "article")
            order.append(k)
        if r["kind"] != "article" or (r.get("text") or "").strip():
            recs[k]["units"].append({"unit_id": r["unit_id"], "kind": r["kind"], "label": r.get("label") or "",
                                     "label_ko": r.get("label_ko") or "", "text": r.get("text") or "",
                                     "coverage": cov_by.get(r["unit_id"], {}) and
                                     {x: cov_by[r["unit_id"]][x] for x in ("status", "text_score", "evidence")}})
    for rec in recs.values():
        rec["coverage"] = _coverage_summary(rec["units"])

    def rec_for(key: str) -> dict:
        if key not in recs:
            b = key.startswith("B")
            lbl = (f"부칙 제{key[1:]}조" if b else f"제{key[1:].replace('_', '조의')}조")
            recs[key] = _empty(key, lbl, f"{prefix}.{key}" if not b else f"{prefix}.BUCHIK{key[1:]}", "buchik" if b else "article")
            order.append(key)
        return recs[key]

    def put(rec: dict, sub: str, item: dict, prov: str, file: str) -> None:
        rec["_prov"].add(prov)
        if file not in rec["notes_files"]:
            rec["notes_files"].append(file)
        rec[sub].append(item)

    for d in schema_docs:
        for sec in d.sections:
            rec = rec_for(sec.key)
            for s in sec.subs:
                c = s.canon
                if not c:
                    continue
                sub = ns.SUB_KEY[c]
                if not s.items:
                    rec["_prov"].add(SCHEMA)
                    if d.file not in rec["notes_files"]:
                        rec["notes_files"].append(d.file)
                for it in s.items:
                    j = it.as_json()
                    if c == "Alternatives":
                        a = ns.alt_fields(it.text)
                        j.update(a)
                        j["relations"] = relations_for_names(rels, a["lean"] + a["theorems"])
                        j["relation_theorems_found"] = [t for t in a["theorems"] if any(_name_eq(t, r.get("theorem", "")) for r in rels)]
                        put(rec, sub, _note(j, SCHEMA), SCHEMA, d.file)
                    elif c == "Precedent hooks":
                        put(rec, sub, _hook(j, SCHEMA), SCHEMA, d.file)
                    else:
                        if c == "Reading":
                            j["lean"] = ns.lean_names(it.text)
                        put(rec, sub, _note(j, SCHEMA), SCHEMA, d.file)

    unmatched: list[dict] = []
    for file, items in free:
        for it in items:
            if it.category == "general" or not it.keys:
                unmatched.append({"category": it.category, "heading": it.heading, "text": it.text, "file": file, "line": it.line,
                                  "reason": "general_section" if it.category == "general" else "no_article_reference",
                                  "provenance": BEST})
                continue
            sub = it.category
            for k in it.keys:
                rec = rec_for(k)
                j = {"text": it.text, "file": file, "line": it.line}
                if it.paras.get(k):
                    j["paras"] = it.paras[k]
                if len(it.keys) > 1:
                    j["also"] = [x for x in it.keys if x != k]
                if sub == "alternatives" or it.role == "alternative":
                    names = it.lean + it.theorems
                    j.update({"description": it.text, "lean": it.lean, "theorems": it.theorems, "theorem_none": not it.theorems,
                              "relations": relations_for_names(rels, names)})
                    put(rec, "alternatives", _note(j, BEST), BEST, file)
                elif sub == "precedent_hooks":
                    put(rec, "precedent_hooks", _hook(j, BEST), BEST, file)
                else:
                    if it.lean or it.theorems:
                        j["lean"] = it.lean + it.theorems
                    put(rec, sub, _note(j, BEST), BEST, file)
                if sub != "precedent_hooks":
                    for case in dict.fromkeys(CASE_RE.findall(it.text)):
                        if not any(case in h["text"] for h in rec["precedent_hooks"]):
                            h = {"text": f"{case} (named in the {sub.replace('_', ' ')} note, line {it.line})", "file": file, "line": it.line,
                                 "status": "unverified", "source": "", "provenance": BEST}
                            put(rec, "precedent_hooks", h, BEST, file)

    out = []
    for k in order:
        rec = recs[k]
        p = rec.pop("_prov")
        rec["provenance"] = SCHEMA if p == {SCHEMA} else BEST if p == {BEST} else MIXED if p else NONE
        rec["relations"] = relations_for_key(rels, k)
        out.append(rec)
    out.sort(key=lambda r: (r["kind"] == "buchik", _sortkey(r["key"])))
    if unmatched:
        out.append({"unit_id": None, "key": "general", "kind": "general", "label": "general", "items": unmatched, "provenance": BEST})
    return out, _stats(rows, out, unmatched, free)


def _sortkey(key: str) -> tuple:
    m = re.match(r"[AB](\d+)(?:_(\d+))?", key)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


def _stats(rows, recs, unmatched, free) -> dict:
    arts = [r for r in recs if r["kind"] == "article"]
    exp = set(expected_articles(rows))
    with_notes = [r for r in arts if r["provenance"] != NONE]
    def n_items(r): return sum(len(r[k]) for k in ("reading", "assumptions", "alternatives", "open_questions", "precedent_hooks", "review_candidates"))
    para_units = [u for r in arts for u in r["units"] if u["kind"] != "article"]
    cited = {(r["key"], p) for r in arts for k in ("reading", "assumptions", "alternatives", "open_questions", "review_candidates")
             for it in r[k] for p in it.get("paras", [])}
    para_noted = sum(1 for r in arts for u in r["units"] if u["kind"] == "paragraph"
                     and (r["key"], (cov.parse_uid(u["unit_id"]) or (0, 0, 0))[2]) in cited)
    free_chars = sum(len(i.text) for _, its in free for i in its)
    matched_chars = sum(len(i.text) for _, its in free for i in its if i.category != "general" and i.keys)
    general_chars = sum(len(i.text) for _, its in free for i in its if i.category == "general")
    nomatch_chars = sum(len(u["text"]) for u in unmatched if u["reason"] == "no_article_reference")
    return {
        "articles": len(arts), "articles_expected": len(exp), "articles_with_notes": len(with_notes),
        "articles_in_listing_with_notes": len([r for r in with_notes if r["key"] in exp]),
        "by_provenance": {p: sum(1 for r in recs if r["kind"] != "general" and r["provenance"] == p) for p in (SCHEMA, BEST, MIXED, NONE)},
        "best_effort_share_of_records_with_notes": round(sum(1 for r in with_notes if r["provenance"] in (BEST, MIXED)) / len(with_notes), 3) if with_notes else None,
        "buchik_records": sum(1 for r in recs if r["kind"] == "buchik"),
        "note_items": sum(n_items(r) for r in recs if r["kind"] != "general"),
        "paragraph_units": len(para_units), "paragraphs_with_a_note": para_noted,
        "free_form_chars": free_chars, "free_form_matched_chars": matched_chars,
        "free_form_general_section_chars": general_chars, "free_form_unmatched_chars": nomatch_chars,
        "free_form_unmatched_share": round(nomatch_chars / free_chars, 3) if free_chars else None,
        "unmatched_items": sum(1 for u in unmatched if u["reason"] == "no_article_reference"),
        "general_items": sum(1 for u in unmatched if u["reason"] == "general_section"),
        "coverage": {s: sum(1 for r in arts if r["coverage"].get("status") == s) for s in ("covered", "likely", "partial", "missing")},
    }


# ---------------------------------------------------------------- sheet

def _q(text: str) -> str:
    return "\n".join("> " + ln for ln in (text or "").splitlines() or [""])


def _plist(items: list[dict], title: str, out: list[str], extra=None) -> None:
    out.append(f"**{title}**")
    if not items:
        out.append("- none")
    for it in items:
        lead = f"{''.join(_circ(p) for p in it['paras'])}: " if it.get("paras") else ""
        flag = " [best effort]" if it.get("provenance") == BEST else ""
        out.append(f"- {lead}{it['text'] if 'description' not in it else it['description']}{flag}" + (extra(it) if extra else ""))
    out.append("")


def _circ(n: int) -> str:
    return chr(0x2460 + n - 1) if 1 <= n <= 20 else f"({n})"


def render_sheet(recs: list[dict], stats: dict, title: str = "Review sheet") -> str:
    out = [f"# {title}", "",
           "One block per article: statute text, coverage of each unit by the Lean files, then what the NOTES say. "
           "Items marked `[best effort]` come from a free-form NOTES file and were mapped to the article by its number; "
           "check the wording before relying on the mapping. Everything here is a review candidate, not a finding of error.", "",
           f"- Articles: {stats['articles']} (with notes: {stats['articles_with_notes']}); coverage {stats['coverage']}",
           f"- Provenance of records: {stats['by_provenance']}", ""]
    for r in recs:
        if r["kind"] == "general":
            continue
        cv = r["coverage"].get("status", "n/a")
        out += [f"## {r['label']}" + (f" {r['title']}" if r.get("title") else "") + f"  [{r['unit_id']}] coverage: {cv}; notes: {r['provenance']}", ""]
        if r["text"].strip():
            out += [_q(r["text"]), ""]
        for u in r["units"]:
            if u["kind"] == "article":
                continue
            c = u.get("coverage") or {}
            ev = ""
            if c.get("evidence"):
                e = next((x for x in c["evidence"] if x.get("detail") or x["kind"] != "text"), c["evidence"][0])
                ev = f" ({e['kind']} {e['file']}:{e['line']}" + (f" {e['detail']}" if e.get("detail") else "") + ")"
            out += [_q(f"{u['label'] or u['label_ko']} {u['text']}"), f"  - coverage: {c.get('status', 'n/a')}{ev}", ""]
        if r["provenance"] == NONE:
            out += ["_No note names this article._", ""]
        else:
            _plist(r["reading"], "Reading", out, lambda it: (" Lean: " + ", ".join(f"`{n}`" for n in it["lean"])) if it.get("lean") else "")
            _plist(r["assumptions"], "Assumptions", out)
            out.append("**Alternatives**")
            if not r["alternatives"]:
                out.append("- none")
            for a in r["alternatives"]:
                flag = " [best effort]" if a.get("provenance") == BEST else ""
                out.append(f"- {a['description']}{flag}")
                if a.get("lean"):
                    out.append("  - Lean: " + ", ".join(f"`{n}`" for n in a["lean"]))
                if a.get("theorems"):
                    out.append("  - Theorem: " + ", ".join(f"`{n}`" for n in a["theorems"]))
                for rel in a.get("relations", []):
                    out.append(f"  - relation: {rel['kind']} `{rel['theorem']}` ({rel['from']} -> {rel['to']}) {rel['file']}:{rel['line']}")
            out.append("")
            _plist(r["open_questions"], "Open questions", out)
            _plist(r["precedent_hooks"], "Precedent hooks", out,
                   lambda it: f" ({it['status']}" + (f": {it['source']}" if it.get("source") else "") + ")")
            _plist(r["review_candidates"], "Review candidates", out)
        if r["relations"]:
            out.append("**Relations touching this article (from the Lean checks)**")
            for rel in r["relations"][:12]:
                out.append(f"- {rel['kind']}: `{rel['theorem']}` ({rel['from']} -> {rel['to']}), {rel['file']}:{rel['line']}")
            if len(r["relations"]) > 12:
                out.append(f"- ... {len(r['relations']) - 12} more in review.jsonl")
            out.append("")
    gen = next((r for r in recs if r["kind"] == "general"), None)
    if gen:
        out += ["## General notes (not tied to an article)", "",
                "Items of free-form NOTES with no article reference, and sections about the file as a whole.", ""]
        for u in gen["items"]:
            out.append(f"- [{u['reason']}; {u['category']}; {u['file']}:{u['line']}] {u['text']}")
        out.append("")
    return "\n".join(out)
