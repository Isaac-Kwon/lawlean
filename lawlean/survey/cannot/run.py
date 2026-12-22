# SPDX-License-Identifier: Apache-2.0
"""HS1: scan the pinned legalize-kr text for "할 수 없다" forms, group them, write the run and the Fable packets.

Reads `data/legalize-kr/kr/*/*.md` through the corpus parser (read-only), one law file at a time. Law-level in force: the
frontmatter 시행일자 is on or before the pin date (the same split as survey.common.load_laws); a law whose latest text takes
effect later is `not_yet_in_force` and is counted and packed apart. No model is called here.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterator

from lawlean.corpus import buchik
from lawlean.corpus.ids import label_ko, law_uid, make_uid
from lawlean.corpus.parse import parse_file
from lawlean.quality import dates

from . import extract, groups

PACKET_SIZE = 300
PACKET_MAX = 340
PACKET_FIELDS = ("pid", "uid", "law", "kind", "article", "sentence", "attached", "object", "subject", "condition", "proviso", "group")
IN_FORCE, LATER = "in_force", "not_yet_in_force"
PROMPT = Path(__file__).resolve().parents[3] / "prompts" / "cannot" / "label.md"


def _walk(node: dict, law_id: str, parts: list, labels: list[str], art_label: str) -> Iterator[tuple[str, str, dict]]:
    p = parts + [(node["kind"], node["num"], node["branch"])]
    lab = labels + [label_ko(node["kind"], node["num"], node["branch"])]
    if not node.get("deleted"):
        yield make_uid(law_id, p), "".join(lab), node
    for c in node.get("children", []):
        yield from _walk(c, law_id, p, lab, art_label)


def scan_doc(doc: dict, kind: str, pin_date: str, hits_fn=None, group_fn=None) -> Iterator[dict]:
    """Hit records of one parsed law file (parse_file result). `kind` is the file stem (법률, 시행령, 시행규칙 ...).
    `hits_fn(text)` yields the hits of a unit text and `group_fn(hit)` names its group; the defaults are the HS1 ones (the modal study
    of HS3 passes its own, so the corpus walk, the unit uids and the in-force split are shared)."""
    hits_fn = hits_fn or extract.hits_in_unit
    group_fn = group_fn or (lambda h: groups.stem_class(h["attached"], h["noun"], h["double_negation"]))
    meta = doc["meta"]
    law_id = str(meta.get("법령ID", "")).strip()
    if not law_id:
        return
    title = str(meta.get("제목", ""))
    luid = law_uid(law_id)
    eff = dates.meta_dates(meta)["effective"]
    force = IN_FORCE if (eff or "") <= pin_date else LATER
    base = {"law": title, "law_uid": luid, "kind": kind, "law_kind": str(meta.get("법령구분", "")), "effective": eff, "force": force}

    def emit(uid: str, article: str, unit_label: str, text: str, scope: str, extra: dict) -> Iterator[dict]:
        for h in hits_fn(text):
            cls = group_fn(h)
            yield {"pid": extract.pid_of(uid, h["offset"]), "uid": uid, **base, "article": article, "unit_label": unit_label, "scope": scope,
                   **h, "group": cls, **extra}

    for art in doc["articles"]:
        flags = {"amendment_text": True} if art.get("amendment_text") else {}
        for uid, label, node in _walk(art, law_id, [], [], ""):
            yield from emit(uid, label_ko("article", art["num"], art["branch"]), label, node.get("text", ""), "main", flags)
    for b in doc.get("buchik", []):
        prom = buchik.promulgation_no(b.get("promulgation", ""))
        if b.get("text"):
            yield from emit(buchik.block_uid(luid, prom), "부칙", "부칙", b["text"], "buchik", {})
        for a in b.get("articles", []):
            import re as _re
            m = _re.match(r"제(\d+)조(?:의(\d+))?", a.get("label", ""))
            uid = buchik.article_uid(luid, prom, int(m.group(1)), int(m.group(2) or 0)) if m and prom else buchik.block_uid(luid, prom)
            yield from emit(uid, "부칙 " + a.get("label", ""), "부칙 " + a.get("label", ""), a.get("text", ""), "buchik", {})


def scan_corpus(repo: Path, pin_date: str, limit: int | None = None, say=None, hits_fn=None, group_fn=None) -> Iterator[dict]:
    files = sorted((repo / "kr").glob("*/*.md"))
    if limit:
        files = files[:limit]
    for i, f in enumerate(files, 1):
        if say and i % 250 == 0:
            say(f"scan {i}/{len(files)} {f.parent.name}")
        try:
            doc = parse_file(f)
        except Exception as e:  # noqa: BLE001 - recorded by the caller through the error row
            yield {"error": repr(e), "file": str(f)}
            continue
        yield from scan_doc(doc, f.stem, pin_date, hits_fn, group_fn)


# ── grouping, packets ─────────────────────────────────────────────────────────────────────────────

def group_tables(hits: list[dict]) -> dict:
    by_force = Counter(h["force"] for h in hits)
    by_kind = {fk: Counter(h["kind"] for h in hits if h["force"] == fk) for fk in (IN_FORCE, LATER)}
    by_class = {fk: Counter(h["group"] for h in hits if h["force"] == fk) for fk in (IN_FORCE, LATER)}
    by_role = Counter((h["force"], h["role"]) for h in hits)
    return {"by_force": by_force, "by_kind": by_kind, "by_class": by_class, "by_role": by_role}


def groups_rows(hits: list[dict]) -> list[dict]:
    """One row per (class, attached verb): counts per force and per kind, distinct sentences, top example."""
    acc: dict = {}
    for h in hits:
        r = acc.setdefault((h["group"], h["attached"]), {"group": h["group"], "attached": h["attached"], "hits": 0, "in_force": 0, "not_yet_in_force": 0,
                                                         "passive": 0, "proviso": 0, "junyong": 0, "assertion": 0, "modifier": 0, "result": 0, "other_role": 0,
                                                         "kinds": Counter(), "sents": Counter(), "laws": set(), "example": ""})
        r["hits"] += 1
        r[h["force"]] += 1
        for k in ("passive", "proviso", "junyong"):
            r[k] += bool(h[k])
        r[h["role"] if h["role"] in ("assertion", "modifier", "result") else "other_role"] += 1
        r["kinds"][h["kind"]] += 1
        r["sents"][h["sentence"]] += 1
        r["laws"].add(h["law_uid"])
    rows = []
    for r in acc.values():
        top = r["sents"].most_common(1)[0][0] if r["sents"] else ""
        rows.append({**{k: v for k, v in r.items() if k not in ("kinds", "sents", "laws", "example")},
                     "kind_법률": r["kinds"].get("법률", 0), "kind_시행령": r["kinds"].get("시행령", 0), "kind_시행규칙": r["kinds"].get("시행규칙", 0),
                     "kind_other": sum(v for k, v in r["kinds"].items() if k not in ("법률", "시행령", "시행규칙")),
                     "distinct_sentences": len(r["sents"]), "laws": len(r["laws"]), "example": top[:160]})
    rows.sort(key=lambda r: (-r["hits"], r["group"], r["attached"]))
    return rows


def dedupe(hits: list[dict]) -> tuple[list[dict], dict[str, str]]:
    """Representatives (first in-force hit of an identical sentence and attached verb, else the first) and pid -> representative pid."""
    order = sorted(hits, key=lambda h: (h["force"] != IN_FORCE, h["law_uid"], h["uid"], h["offset"]))
    rep: dict = {}
    alias: dict[str, str] = {}
    reps = []
    for h in order:
        key = (h["sentence"], h["attached"])
        if key in rep:
            alias[h["pid"]] = rep[key]
            continue
        rep[key] = h["pid"]
        reps.append(h)
    return reps, alias


def packet_line(h: dict) -> dict:
    return {k: h.get(k) for k in PACKET_FIELDS} | {"role": h["role"], "form": h["form"]}


def build_packets(reps: list[dict]) -> list[tuple[str, list[dict]]]:
    """[(packet name, lines)]. Groups stay together: a group over PACKET_SIZE is split into balanced chunks, smaller groups
    are combined (first fit, never over PACKET_MAX). In-force and not-yet-in-force lines are packed apart."""
    out: list[tuple[str, list[dict]]] = []
    for fk, prefix in ((IN_FORCE, "p"), (LATER, "future")):
        by: dict[str, list[dict]] = defaultdict(list)
        for h in reps:
            if h["force"] == fk:
                by[h["group"]].append(h)
        chunks: list[tuple[str, list[dict]]] = []
        for g in sorted(by, key=lambda g: -len(by[g])):
            rows = sorted(by[g], key=lambda h: (h["attached"], h["law_uid"], h["uid"], h["offset"]))
            n = -(-len(rows) // PACKET_SIZE)
            size = -(-len(rows) // n)
            for i in range(n):
                chunks.append((g, rows[i * size:(i + 1) * size]))
        bins: list[list] = []
        for g, rows in sorted(chunks, key=lambda c: -len(c[1])):
            for b in bins:
                if sum(len(r) for _, r in b) + len(rows) <= PACKET_MAX:
                    b.append((g, rows))
                    break
            else:
                bins.append([(g, rows)])
        for i, b in enumerate(bins, 1):
            lines = [packet_line(h) for _, rows in sorted(b, key=lambda c: c[0]) for h in rows]
            out.append((f"{prefix}{i:02d}", lines))
    return out


def prompt_sha() -> str:
    return hashlib.sha256(PROMPT.read_bytes()).hexdigest()


def write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=False) + "\n")


def write_tsv(path: Path, cols: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols) + "\n")


def top_examples(hits: list[dict], n: int = 3) -> dict:
    by: dict[str, Counter] = defaultdict(Counter)
    for h in hits:
        by[h["group"]][(h["attached"], h["sentence"][:200])] += 1
    return {g: [{"attached": a, "sentence": s, "count": c} for (a, s), c in cnt.most_common(n)] for g, cnt in by.items()}


def run(repo: Path, out_dir: Path, pin_date: str, limit: int | None = None, say=None) -> dict:
    t0 = time.monotonic()
    say = say or (lambda m: print(m, file=sys.stderr, flush=True))
    hits, errors = [], []
    for r in scan_corpus(repo, pin_date, limit, say):
        (errors if "error" in r else hits).append(r)
    say(f"scanned: {len(hits)} hits, {len(errors)} parse errors")
    hits.sort(key=lambda h: (h["force"] != IN_FORCE, h["law_uid"], h["uid"], h["offset"]))
    write_jsonl(out_dir / "hits.jsonl", hits)
    rows = groups_rows(hits)
    cols = ["group", "attached", "hits", "in_force", "not_yet_in_force", "kind_법률", "kind_시행령", "kind_시행규칙", "kind_other", "distinct_sentences",
            "laws", "passive", "proviso", "junyong", "assertion", "modifier", "result", "other_role", "example"]
    write_tsv(out_dir / "groups.tsv", cols, rows)
    reps, alias = dedupe(hits)
    packets = build_packets(reps)
    (out_dir / "packets").mkdir(exist_ok=True)
    pk = []
    for name, lines in packets:
        write_jsonl(out_dir / "packets" / f"{name}.jsonl", lines)
        pk.append({"packet": f"packets/{name}.jsonl", "lines": len(lines), "groups": dict(Counter(l["group"] for l in lines))})
    write_tsv(out_dir / "pid_alias.tsv", ["pid", "representative"], [{"pid": a, "representative": r} for a, r in sorted(alias.items())])
    t = group_tables(hits)
    cls_rows = [{"group": g, "hits": t["by_class"][IN_FORCE].get(g, 0) + t["by_class"][LATER].get(g, 0), "in_force": t["by_class"][IN_FORCE].get(g, 0),
                 "not_yet_in_force": t["by_class"][LATER].get(g, 0)} for g in sorted(set(t["by_class"][IN_FORCE]) | set(t["by_class"][LATER]))]
    cls_rows.sort(key=lambda r: -r["hits"])
    summary = {
        "schema": "lawlean.cannot-study/v1",
        "hits": len(hits), "in_force": t["by_force"].get(IN_FORCE, 0), "not_yet_in_force": t["by_force"].get(LATER, 0),
        "distinct_sentences": len({h["sentence"] for h in hits}), "representatives": len(reps), "aliased": len(alias),
        "parse_errors": errors[:20], "n_parse_errors": len(errors),
        "by_kind": {fk: dict(t["by_kind"][fk].most_common()) for fk in (IN_FORCE, LATER)},
        "by_class": cls_rows,
        "by_role": {f"{f}|{r}": n for (f, r), n in sorted(t["by_role"].items())},
        "double_negation": sum(1 for h in hits if h["double_negation"]),
        "passive": sum(1 for h in hits if h["passive"]), "proviso": sum(1 for h in hits if h["proviso"]), "junyong": sum(1 for h in hits if h["junyong"]),
        "with_object": sum(1 for h in hits if h["object"]), "with_subject": sum(1 for h in hits if h["subject"]), "with_condition": sum(1 for h in hits if h["condition"]),
        "attached_verbs": len({h["attached"] for h in hits}),
        "top_attached": [{"attached": a, "group": g, "hits": n} for (a, g), n in Counter((h["attached"], h["group"]) for h in hits).most_common(40)],
        "examples": top_examples(hits),
        "packets": pk, "packet_size": PACKET_SIZE, "prompt": "prompts/cannot/label.md", "prompt_sha256": prompt_sha(),
        "note": "heuristic fields (object, subject, condition, group) are review aids; law-level in force by frontmatter 시행일자 <= pin date",
        "seconds": round(time.monotonic() - t0, 1),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return summary
