# SPDX-License-Identifier: Apache-2.0
"""I1 and I2 (LAWGO_ANALYSES §2 I): does our parse of a pinned statute segment it like law.go.kr, unit by unit, and do the
unit text hashes of the export agree.

For every pinned law whose MST has an eflaw body in the cache (and, among several effective dates of that MST, the one
of the pinned file), the units 조/항/호/목 of the body are built with the ids and the text normalization of stage 01
(eflaw.py) and put next to the units of the pinned parse. Rows are review candidates: a difference can sit in either side.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.export.textref import unit_hash
from lawlean.graph import lawgo_links
from lawlean.officialcheck.job import SNAPSHOT, Job, jsonl
from lawlean.platform import view

from . import eflaw

RE_FILE = re.compile(r"(\d+)-(\d{8})\.json")
SHOW = 300
KINDS = ("article", "paragraph", "item", "subitem")


def eflaw_index(cache: Path) -> dict[str, list[tuple[str, str]]]:
    """{MST: [(effective date, file name)]} of the eflaw bodies in the cache (one directory scan)."""
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    d = Path(cache) / "eflaw"
    if d.is_dir():
        with os.scandir(d) as it:
            for e in it:
                m = RE_FILE.fullmatch(e.name)
                if m:
                    out[m[1]].append((m[2], e.name))
    return {k: sorted(v) for k, v in out.items()}


def digits(s) -> str:
    return re.sub(r"\D", "", str(s or ""))[:8]


def pick_file(files: list[tuple[str, str]], effective: str) -> tuple[str, str, bool]:
    """(effective, file name, exact): the body of the pinned effective date, else the nearest earlier one, else the first."""
    for ef, name in files:
        if ef == effective:
            return ef, name, True
    earlier = [x for x in files if x[0] <= effective]
    ef, name = earlier[-1] if earlier else files[0]
    return ef, name, False


def snapshot_bodies(job: Job, chosen: dict[str, str]) -> None:
    """Record the eflaw files this run reads ({law uid: file name}) as the run's input snapshot."""
    if job.reuse:
        src = next((p for p in (job.reuse, job.reuse / SNAPSHOT, job.reuse / "tool" / SNAPSHOT) if p.is_file()), None)
        if src is None:
            raise SystemExit(f"no {SNAPSHOT} in {job.reuse.name}")
        rows = [r for r in jsonl(src) if r["path"].startswith("eflaw/")]
        too_new = 0
    else:
        import hashlib
        cutoff = time.time() - (job.settle if job.settle > 0 else -3600.0)
        rows, too_new = [], 0
        names = sorted(chosen.values())
        for i, name in enumerate(names, 1):
            job.tick("snapshot", i, len(names), name)
            p = job.cache / "eflaw" / name
            st = p.stat()
            if st.st_mtime > cutoff:
                too_new += 1
                continue
            data = p.read_bytes()
            rows.append({"path": f"eflaw/{name}", "size": st.st_size, "sha256": hashlib.sha256(data).hexdigest()})
    lawgo_links.write_snapshot(job.dest / SNAPSHOT, rows)
    job.snapshot_paths = [r["path"] for r in rows]
    job.step("snapshot", "Snapshot the eflaw bodies read", "읽는 eflaw 본문 스냅숏",
             {"files": len(rows), **({"too_recent": too_new} if too_new else {})}, [job.output(SNAPSHOT, len(rows), intermediate=True)])


def pinned_units(path: Path, wanted: set[str]) -> dict[str, dict[str, dict]]:
    """{law uid: {unit uid: unit}} of the articles of the wanted laws (no 부칙 units)."""
    out: dict[str, dict[str, dict]] = {u: {} for u in wanted}
    for d in jsonl(path):
        if d["law_uid"] in out and not any(s.startswith("B") for s in d["uid"].split(".")[1:2]):
            out[d["law_uid"]][d["uid"]] = d
    return out


def cut(s: str) -> str:
    return s if len(s) <= SHOW else s[:SHOW] + "…"


def classify(p: dict, o: dict) -> str:
    """The class of one unit present on both sides ("same" when nothing differs)."""
    if bool(p.get("deleted")) != bool(o["deleted"]):
        return "deleted_differs"
    if p["text"] == o["text"] and (p.get("title") or "") == o["title"]:
        return "same"
    if p["text"] == o["text"]:
        return "title_differs"
    if eflaw.fold(p["text"]) == eflaw.fold(o["text"]) and eflaw.fold(p.get("title") or "") == eflaw.fold(o["title"]):
        return "layout_only"
    return "text_differs"


def run(job: Job, want_hashes: bool) -> dict:
    """The shared pass. Returns {rows, laws, hashes, counts}; the callers write what they report."""
    laws = job.laws()
    only = job.selected(laws)
    index = eflaw_index(job.cache)
    if not index:
        raise SystemExit("no eflaw bodies under the cache directory (collect target eflaw)")
    chosen: dict[str, tuple[str, str, bool]] = {}
    no_body = 0
    for uid, law in sorted(laws.items()):
        if only is not None and uid not in only:
            continue
        files = index.get(str(law.get("mst")))
        if not files:
            no_body += 1
            continue
        chosen[uid] = pick_file(files, digits(law.get("effective")))
    snapshot_bodies(job, {u: c[1] for u, c in chosen.items()})
    have = set(job.snapshot_paths)
    chosen = {u: c for u, c in chosen.items() if f"eflaw/{c[1]}" in have}
    job.step("select", "Pinned laws with an official body of the same MST", "같은 MST의 공식 본문이 있는 고정 법령",
             {"pinned_laws": len(laws) if only is None else len(only), "without_body": no_body, "compared": len(chosen),
              "other_effective_date": sum(1 for c in chosen.values() if not c[2])})
    pinned = pinned_units(job.graph / "units.jsonl", set(chosen))

    rows, per_law, hashes = [], [], []
    counts: Counter = Counter()
    by_kind: dict[str, Counter] = defaultdict(Counter)
    for i, (uid, (ef, name, exact)) in enumerate(sorted(chosen.items()), 1):
        job.tick("compare", i, len(chosen), uid)
        body = json.loads((job.cache / "eflaw" / name).read_bytes())
        law = laws[uid]
        off = {u["uid"]: u for u in eflaw.units(law["law_id"], body)}
        pin = pinned[uid]
        c: Counter = Counter()
        for unit_id in sorted(set(pin) | set(off), key=lambda s: (len(s.split(".")), s)):
            p, o = pin.get(unit_id), off.get(unit_id)
            kind = (p or o)["kind"]
            if p is None:
                cls = "only_in_official"
            elif o is None:
                cls = "only_in_pinned"
            else:
                cls = classify(p, o)
            c[cls] += 1
            by_kind[kind][cls] += 1
            ph = unit_hash(kind, p.get("title") or "", p["text"]) if p else ""
            oh = unit_hash(kind, o["title"], o["text"]) if o else ""
            if want_hashes and p and o:
                hashes.append({"uid": unit_id, "kind": kind, "pinned_hash": ph, "official_hash": oh, "agree": ph == oh})
            if cls != "same":
                rows.append({"uid": unit_id, "law_uid": uid, "law_title": law["title"], "kind": kind, "class": cls,
                             "pinned_text": cut((p or {}).get("text", "")), "official_text": cut((o or {}).get("text", "")),
                             "pinned_title": (p or {}).get("title", ""), "official_title": (o or {}).get("title", ""),
                             "pinned_hash": ph, "official_hash": oh,
                             "amendment_text": bool(p and p.get("amendment_text"))})
        n_p, n_o = len(pin), len(off)
        per_law.append({"law_uid": uid, "title": law["title"], "mst": str(law["mst"]), "pinned_effective": digits(law.get("effective")),
                        "official_effective": ef, "same_effective_date": exact, "units_pinned": n_p, "units_official": n_o,
                        "same": c["same"], "layout_only": c["layout_only"],
                        "text_differs": c["text_differs"] + c["title_differs"] + c["deleted_differs"],
                        "only_in_pinned": c["only_in_pinned"], "only_in_official": c["only_in_official"],
                        "agreement": round(c["same"] / max(1, n_p + c["only_in_official"]), 4)})
        counts.update(c)
    total = sum(counts.values())
    return {"rows": rows, "laws": per_law, "hashes": hashes, "by_kind": by_kind, "no_body": no_body,
            "counts": {"laws_compared": len(chosen), "laws_without_body": no_body,
                       "laws_other_effective_date": sum(1 for c in chosen.values() if not c[2]),
                       "units": total, **{f"units_{k}": v for k, v in sorted(counts.items())},
                       "agreement": round(counts["same"] / total, 4) if total else 0.0}}


# ── the two reports ──────────────────────────────────────────────────────────────────────────────────

COLS = [view.col("uid", "Unit", "unit_id", "단위"), view.col("class", "Class", "text", "분류"),
        view.col("kind", "Kind", "text", "종류"), view.col("pinned_text", "Pinned parse", "text", "고정 말뭉치 파싱"),
        view.col("official_text", "law.go.kr", "text", "law.go.kr"), view.col("law_title", "Law", "text", "법령")]
COLS_LAW = [view.col("law_uid", "Law", "law_id", "법령"), view.col("title", "Title", "text", "법령명"),
            view.col("units_pinned", "Pinned units", "int", "고정 단위"), view.col("units_official", "Official units", "int", "공식 단위"),
            view.col("same", "Same", "int", "일치"), view.col("layout_only", "Layout only", "int", "띄어쓰기만 다름"),
            view.col("text_differs", "Text differs", "int", "내용 다름"), view.col("only_in_pinned", "Only pinned", "int", "고정에만"),
            view.col("only_in_official", "Only official", "int", "공식에만"), view.col("agreement", "Agreement", "percent", "일치율")]
COLS_HASH = [view.col("uid", "Unit", "unit_id", "단위"), view.col("class", "Class", "text", "분류"),
             view.col("pinned_hash", "Pinned hash", "text", "고정 해시"), view.col("official_hash", "Official hash", "text", "공식 해시"),
             view.col("pinned_text", "Pinned text", "text", "고정 본문"), view.col("official_text", "law.go.kr text", "text", "공식 본문")]


def parse_vs_official(job: Job) -> None:
    r = run(job, want_hashes=False)
    rows = [x for x in r["rows"]]
    rows.sort(key=lambda x: (x["class"], x["law_uid"], x["uid"]))
    o_laws = job.table("parse_laws.jsonl", r["laws"], intermediate=True)
    job.step("compare", "Compare the units of each law", "법령별 단위 비교", r["counts"], [o_laws])
    kinds = {k: dict(v) for k, v in r["by_kind"].items()}
    o_rows = job.table("rows.jsonl", rows)
    job.step("candidates", "Units that differ", "다른 단위", {"candidates": len(rows), **dict(Counter(x["class"] for x in rows))}, [o_rows])
    job.finish("official_parse_vs_official", "Our parse against the law.go.kr bodies", "우리 파싱과 law.go.kr 본문 비교", METHOD_I1,
               {**r["counts"], "candidates": len(rows), "class": dict(Counter(x["class"] for x in rows))},
               [(o_rows, "Units that differ", "다른 단위", COLS, rows), (o_laws, "Agreement per law", "법령별 일치", COLS_LAW, r["laws"])],
               meta={"by_kind": kinds, "text_view": {"left": "pinned_text", "right": "official_text"}})


def unit_hashes(job: Job) -> None:
    r = run(job, want_hashes=True)
    hashes = r["hashes"]
    rows = [{**x, "class": x["class"] if x["class"].startswith("only_") else "hash_differs"}
            for x in r["rows"] if x["class"].startswith("only_") or x["pinned_hash"] != x["official_hash"]]
    rows.sort(key=lambda x: (x["class"], x["law_uid"], x["uid"]))
    agree = sum(1 for h in hashes if h["agree"])
    o_h = job.table("unit_hashes.jsonl", hashes, intermediate=True)
    job.step("hash", "Hash every unit on both sides", "양쪽 단위의 해시", {"matched_units": len(hashes), "agree": agree,
                                                                 "differ": len(hashes) - agree}, [o_h])
    o_rows = job.table("rows.jsonl", rows)
    job.step("candidates", "Units whose hash differs or that exist on one side only", "해시가 다르거나 한쪽에만 있는 단위",
             {"candidates": len(rows)}, [o_rows])
    counts = {**r["counts"], "matched_units": len(hashes), "hash_agree": agree, "hash_differ": len(hashes) - agree,
              "hash_agreement": round(agree / len(hashes), 4) if hashes else 0.0, "candidates": len(rows),
              "class": dict(Counter(x["class"] for x in rows))}
    job.finish("official_unit_hashes", "Unit text hashes against law.go.kr", "단위 본문 해시와 law.go.kr 비교", METHOD_I2, counts,
               [(o_rows, "Hashes that differ", "다른 해시", COLS_HASH, rows)], meta={"hash": "lawlean.export.textref.unit_hash/16"})


METHOD_I1 = """# Our parse against law.go.kr (I1)

For each pinned law whose MST has an `eflaw` body in the cache (the body of the pinned effective date when the MST has
several), the units 조/항/호/목 of the body are built with the unit ids and the text normalization of stage 01 (amendment
tags removed, `\\.` unescaped, whitespace collapsed; the 조 text is without its `제N조(제목)` head and the title is kept
apart; 항/호/목 numbers are cut off the text). They are matched with the units of the pinned parse by unit id.

Classes of a unit that is not identical on both sides:

- `layout_only`: the same wording once spaces, quotes and middle-dot variants are ignored.
- `text_differs`: the wording differs.
- `title_differs`: the 조 title differs, the text is the same.
- `deleted_differs`: one side reads the unit as deleted.
- `only_in_pinned`: our parse made a unit that the official body does not have (an extra split, or text the official
  answer holds inside another unit).
- `only_in_official`: the official body has a unit our parse did not make.

Not compared: 부칙, 별표 and the headings (편장절관). Units below an amending article carry `amendment_text`: their
wording is quoted from the amended law.

Caveats: rows are review candidates, not errors. Either side can be the one that is off: law.go.kr text has its own
layout quirks (lost spaces at line breaks, items inlined into a 항). The agreement per law is in `parse_laws.jsonl`."""

METHOD_I2 = """# Unit text hashes against law.go.kr (I2)

The same unit pairs as I1. For each unit that exists on both sides the hash of the export (`unit_hash`, first 16 hex digits
of the SHA-256 of the normalized text, with the heading for a 조) is computed from the pinned parse and from the official
body, normalized the same way. `unit_hashes.jsonl` lists every matched unit with both hashes and whether they agree; the
viewer's text-reference check (D3.3) can only match units whose hashes agree.

Classes in `rows.jsonl`: `hash_differs` (the hashes differ for the units on both sides), `only_in_pinned`,
`only_in_official`.

Caveats: rows are review candidates, not errors. A difference is often layout only (see I1 for the split); the hash is
exact, so one lost space is enough."""
