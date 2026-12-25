# SPDX-License-Identifier: Apache-2.0
"""FN6: join the findings of the no-harness side (FN5 relations, NOTES review candidates and open questions) with the
findings of the harness side (IR candidates and open questions of f6-interpret runs, their check issues, the verdicts
of codes_judge, optionally the issue lists of an f6_compare) per unit.

A unit is an article (`A12`) or a paragraph (`A12.P3`) of the units listing. Signals:

  free     reading_relation  `*_implies_chosen`, `implies`, `equivalent` theorem: a rejected reading and its proved relation
           redundancy        `*_follows_from_*` / redundant theorem: a paragraph that adds nothing under the others
           naive_reading     `naive_*_collapses` / `_fails`: the naive reading breaks
           free_candidate    review candidate of the NOTES (best effort for free-form notes)
           free_question     open question of the NOTES (context, not a flag)
  harness  candidate         IR `candidate: gap | tension | drafting`
           judge_error       an error entry in a codes_judge verdict
           judge_candidate   `review_candidate: true` of a verdict
           compare_issue     issue of the harness side in an f6_compare pass 2
           check_warn        warning of the interpretation check (only non-xref warnings count as a flag)
           harness_question  IR `question:` (context, not a flag)

Join classes per unit (a unit is in the join when either side flags it):
  agree_unit      both sides flag the same paragraph
  agree_article   both flag the article, not the same paragraph (or one side has no paragraph); a row with one empty side
                  is the other side's flag in an article that the first side flags elsewhere
  free_only       only the no-harness side flags it
  harness_only    only the harness side flags it
  conflict        the no-harness side proves a paragraph redundant while the harness lists a `gap` on that paragraph (or on
                  the article without naming a paragraph)
Findings (findings.jsonl) are read by `lawlean/interp/findings.py` (E2): `code` is the class (free_* per signal kind
and join_* per join class), `unit` the unit uid. They are review candidates, not errors.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.codes.build import irparse
from lawlean.nh import leanscan, notes_schema as ns

FREE_REL = {"implies_chosen": "reading_relation", "implies": "reading_relation", "equivalent": "reading_relation",
            "follows_from": "redundancy", "redundancy": "redundancy", "naive_collapses": "naive_reading",
            "naive_fails": "naive_reading"}
FREE_FLAGS = ("reading_relation", "redundancy", "naive_reading", "free_candidate")
HARNESS_FLAGS = ("candidate", "judge_error", "judge_candidate", "compare_issue", "check_warn")
CLASSES = ("agree_unit", "agree_article", "free_only", "harness_only", "conflict")
UNIT_RE = re.compile(r"^(A\d+(?:_\d+)?|B\d+)(?:\.P(\d+))?")


def split_key(key: str) -> tuple[str, int | None]:
    m = UNIT_RE.match(key)
    return (m.group(1), int(m.group(2)) if m.group(2) else None) if m else (key, None)


def uid_key(uid: str) -> str:
    """`L001444.A12.P3.I2` -> `A12.P3`; `L001444.A12` -> `A12`."""
    parts = uid.split(".")[1:]
    keep = [p for p in parts if re.fullmatch(r"A\d+(?:_\d+)?|B\d+|P\d+", p)]
    return ".".join(keep[:2])


def text_paras(text: str, article: int) -> list[int]:
    out = []
    for r, _ in leanscan.comment_refs(text):
        if r.article == article and r.para and r.para not in out:
            out.append(r.para)
    return out


def _sig(source: str, kind: str, key: str, text: str, run: str, detail: str = "", **extra) -> dict:
    a, p = split_key(key)
    r = {"side": "free" if kind in FREE_FLAGS + ("free_question",) else "harness", "kind": kind, "source": source, "article": a,
         "para": p, "text": " ".join((text or "").split())[:300], "run": run, "detail": detail}
    r.update(extra)
    return r


# ---------------------------------------------------------------- free side

def free_signals(rels: list[dict], review_rows: list[dict], run: str) -> list[dict]:
    out = []
    for r in rels:
        kind = FREE_REL.get(r["kind"])
        if not kind:
            continue
        keys = [k for k in (r.get("to_units") or []) if k] or [k for k in (r.get("from_units") or []) if k]
        for k in dict.fromkeys(keys) or [""]:
            if not k:
                continue
            out.append(_sig("relations", kind, k, r.get("statement", ""), run, r["theorem"], theorem=r["theorem"],
                            file=r.get("file", ""), line=r.get("line", 0)))
    for rec in review_rows:
        key = rec.get("key") or ""
        if not key:
            continue
        for sub, kind in (("review_candidates", "free_candidate"), ("open_questions", "free_question")):
            for it in rec.get(sub) or []:
                paras = it.get("paras") or [None]
                for p in paras[:3]:
                    k = f"{key}.P{p}" if p else key
                    out.append(_sig("review", kind, k, it.get("text", ""), run, it.get("provenance", ""),
                                    file=it.get("file", ""), line=it.get("line", 0)))
    return out


# ---------------------------------------------------------------- harness side

def _article_key_of_ir(short: str) -> str:
    return short


def ir_signals(path: Path, run: str) -> list[dict]:
    ir = irparse.parse_file(path)
    out = []
    for art in ir.articles:
        a = int(re.match(r"A(\d+)", art.short).group(1)) if re.match(r"A\d+", art.short) else 0
        for at in art.attrs:
            if at.key == "candidate":
                f = irparse.split_fields(at.value)
                kind, text = (f[0], f[1]) if len(f) > 1 else ("", at.value)
                paras = text_paras(text, a)
                keys = [f"{art.short}.P{p}" for p in paras] or [art.short]
                for k in keys:
                    out.append(_sig("ir", "candidate", k, text, run, kind, candidate_kind=kind, cites=f[2] if len(f) > 2 else "",
                                    file=Path(path).name, line=at.line))
            elif at.key == "question":
                paras = text_paras(at.value, a)
                for k in [f"{art.short}.P{p}" for p in paras] or [art.short]:
                    out.append(_sig("ir", "harness_question", k, at.value, run, "", file=Path(path).name, line=at.line))
    return out


def issue_signals(path: Path, run: str) -> list[dict]:
    out = []
    for it in json.loads(path.read_text(encoding="utf-8")):
        k = uid_key(it.get("article") or "")
        if not k:
            continue
        flag = it.get("check") != "xref"
        out.append(_sig("issues", "check_warn" if flag else "harness_question", k, it.get("msg", ""), run, it.get("check", ""),
                        severity=it.get("severity", ""), where=it.get("where", "")) | ({} if flag else {"kind": "check_context"}))
    return out


def judge_signals(run_dir: Path, run: str) -> list[dict]:
    key = json.loads((run_dir / "key" / "key.json").read_text(encoding="utf-8"))
    out = []
    for vf in sorted((run_dir / "verdicts").glob("*.jsonl")):
        for ln in vf.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            v = json.loads(ln)
            entry = key.get(v["packet_id"]) or {}
            # a packet whose reading was altered on purpose says nothing about the unit; a key without `variant` is older
            if entry.get("variant", "orig") != "orig":
                continue
            unit = entry.get("unit_id")
            k = uid_key(unit or "")
            if not k:
                continue
            for e in v.get("errors") or []:
                out.append(_sig("judge", "judge_error", k, e.get("note", ""), run, f"{e.get('type', '')}:{e.get('item', '')}",
                                judge=v.get("judge", "")))
            if v.get("review_candidate"):
                out.append(_sig("judge", "judge_candidate", k, v.get("comment", ""), run, "review_candidate", judge=v.get("judge", "")))
    return out


def compare_signals(run_dir: Path, run: str) -> list[dict]:
    keyf = run_dir / "key" / "key.json"
    side = json.loads(keyf.read_text(encoding="utf-8")).get("harness", "Y") if keyf.is_file() else "Y"
    out = []
    for vf in sorted((run_dir / "verdicts").glob("pass2_*.jsonl")):
        for ln in vf.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            v = json.loads(ln)
            for t in (v.get("issues") or {}).get(side, []):
                out.append(_sig("compare", "compare_issue", f"A{v['article']}", t, run, side))
    return out


# ---------------------------------------------------------------- join

def join(signals: list[dict], prefix: str) -> list[dict]:
    by_art: dict[str, list[dict]] = defaultdict(list)
    for s in signals:
        by_art[s["article"]].append(s)
    rows = []
    for art, sigs in by_art.items():
        free = [s for s in sigs if s["kind"] in FREE_FLAGS]
        har = [s for s in sigs if s["kind"] in HARNESS_FLAGS]
        if not free and not har:
            continue
        fp = {s["para"] for s in free if s["para"]}
        hp = {s["para"] for s in har if s["para"]}
        units: list[tuple[str, list[dict], list[dict]]] = []
        for p in sorted(fp | hp):
            units.append((f"{art}.P{p}", [s for s in free if s["para"] == p], [s for s in har if s["para"] == p]))
        art_free = [s for s in free if not s["para"]]
        art_har = [s for s in har if not s["para"]]
        if art_free or art_har or not units:
            units.append((art, art_free, art_har))
        for key, f, h in units:
            if f and h:
                cls = "agree_unit" if "." in key else "agree_article"
            elif f:
                cls = "agree_article" if har else "free_only"
            else:
                cls = "agree_article" if free else "harness_only"
            para = split_key(key)[1]
            if any(s["kind"] == "redundancy" for s in f) and any(
                    s.get("candidate_kind") == "gap" and (para is None or s["para"] in (None, para)) for s in har):
                cls = "conflict"
            rows.append({"unit": f"{prefix}.{key}" if prefix else key, "key": key, "article": art, "class": cls,
                         "free": _fold(f), "harness": _fold(h)})
    rows.sort(key=lambda r: (int(re.sub(r"\D", "", r["article"].split("_")[0]) or 0), r["key"]))
    return rows


def _fold(sigs: list[dict]) -> dict:
    return {"kinds": dict(Counter(s["kind"] for s in sigs)),
            "items": [{k: v for k, v in s.items() if k in ("kind", "source", "text", "detail", "theorem", "candidate_kind", "run", "file", "line")}
                      for s in sigs[:6]]}


def to_findings(rows: list[dict], signals: list[dict], prefix: str) -> list[dict]:
    out = []
    n = 0
    for s in signals:
        if s["kind"] not in FREE_FLAGS:
            continue
        n += 1
        key = s["article"] + (f".P{s['para']}" if s["para"] else "")
        out.append({"id": f"fn6-{n:04d}", "code": s["kind"] if s["kind"].startswith("free_") else f"free_{s['kind']}",
                    "unit": f"{prefix}.{key}", "info": (s["detail"] or s["text"])[:160], "run": s["run"]})
    for r in rows:
        n += 1
        out.append({"id": f"fn6-{n:04d}", "code": f"join_{r['class']}", "unit": r["unit"], "join_class": r["class"],
                    "info": ", ".join(f"{k}:{v}" for k, v in {**r["free"]["kinds"], **r["harness"]["kinds"]}.items())})
    return out


def summarise(rows: list[dict], signals: list[dict]) -> dict:
    arts = {r["article"] for r in rows}
    return {"signals": len(signals), "signals_by_kind": dict(sorted(Counter(s["kind"] for s in signals).items())),
            "join_rows": len(rows), "by_class": {c: sum(1 for r in rows if r["class"] == c) for c in CLASSES},
            "articles_with_a_flag": len(arts),
            "articles_flagged_by_both": len({r["article"] for r in rows if r["class"] in ("agree_unit", "agree_article", "conflict")})}


def render(rows: list[dict], summ: dict, title: str) -> str:
    out = [f"# {title}", "", "Findings of the no-harness side joined with the harness side per unit (FN6). Review candidates, not errors.", "",
           f"{summ['signals']} signals, {summ['join_rows']} joined units in {summ['articles_with_a_flag']} articles.", "",
           "| class | units |", "|---|---|"] + [f"| {c} | {n} |" for c, n in summ["by_class"].items()] + [""]
    for c in CLASSES:
        sub = [r for r in rows if r["class"] == c]
        if not sub:
            continue
        out += [f"## {c} ({len(sub)})", ""]
        for r in sub[:60]:
            f = ", ".join(f"{k}:{v}" for k, v in r["free"]["kinds"].items()) or "-"
            h = ", ".join(f"{k}:{v}" for k, v in r["harness"]["kinds"].items()) or "-"
            out.append(f"- `{r['unit']}` free [{f}] / harness [{h}]")
        if len(sub) > 60:
            out.append(f"- ... {len(sub) - 60} more in join.jsonl")
        out.append("")
    return "\n".join(out) + "\n"
