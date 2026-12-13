# SPDX-License-Identifier: Apache-2.0
"""In-force texts in place of pinned ones (G7.2, `02_build_graph --overlay DIR`).

The pinned corpus holds, for 349 laws, a version that takes effect after the reference date, or only a repeal stub.
F7.2 collects the text in force on the reference date. DIR has the layout of the pinned corpus
(`kr/<dir>/<kind>.md`, the same frontmatter). A law of DIR replaces the pinned law with the same 법령ID; a law the
pinned corpus lacks is added. The replacement is made in the enumeration directory of the run (laws.jsonl, units.jsonl,
parsed/), which 02 reads next, so every later file (edges, terms, analyses) is built on the overlaid text. The pinned
copy of a replaced law stays in the run directory as `overlay_replaced.jsonl` (its laws.jsonl row), and
`overlay.json` lists every file used with its sha256 and the law it replaced.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

from lawlean.corpus.ids import law_uid, normalize_title
from lawlean.corpus.parse import parse_file
from lawlean.quality import dates


def _enumerate_module():
    here = Path(__file__).resolve().parents[2] / "scripts" / "01_enumerate.py"
    spec = importlib.util.spec_from_file_location("enumerate_stage", here)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def overlay_files(overlay: Path) -> list[Path]:
    return sorted(Path(overlay).glob("kr/*/*.md"))


def apply(out: Path, overlay: Path, say=lambda s: None) -> dict:
    """Replace or add the laws of `overlay` in the enumeration `out`. Returns the report written to overlay.json."""
    out, overlay = Path(out), Path(overlay)
    enum = _enumerate_module()
    laws = [json.loads(l) for l in (out / "laws.jsonl").open(encoding="utf-8")]
    by_uid = {l["uid"]: l for l in laws}
    new_rows: dict[str, dict] = {}
    new_units: dict[str, list[dict]] = {}
    report = {"overlay": str(overlay), "replaced": [], "added": []}
    for f in overlay_files(overlay):
        doc = parse_file(f)
        meta = doc["meta"]
        law_id = str(meta.get("법령ID", "")).strip()
        if not law_id:
            raise ValueError(f"{f}: no 법령ID")
        uid = law_uid(law_id)
        title = str(meta.get("제목", ""))
        units: list[dict] = []
        for a in doc["articles"]:
            enum.walk_units(law_id, title, a, units)
        old = by_uid.get(uid)
        row = {
            "uid": uid, "law_id": law_id, "mst": meta.get("법령MST"), "title": title, "title_norm": normalize_title(title),
            "original_title": meta.get("원본제목"), "kind": meta.get("법령구분"), "ministries": meta.get("소관부처") or [],
            **dates.meta_dates(meta), "status": meta.get("상태"),
            "file": "overlay/" + f.relative_to(overlay).as_posix(), "dir": f.parent.name,
            "parent_title": enum.guess_parent_title(title), "n_articles": len(doc["articles"]),
            "n_deleted_articles": sum(a["deleted"] for a in doc["articles"]), "n_units": len(units),
            "n_buchik_blocks": len(doc["buchik"]), "n_attachments": len(meta.get("첨부파일") or []),
            "parent_uid": (old or {}).get("parent_uid"), "law_uid_root": (old or {}).get("law_uid_root"),
        }
        doc["uid"] = uid
        (out / "parsed" / f"{uid}.json").write_text(json.dumps(doc, ensure_ascii=False, default=str), encoding="utf-8")
        new_rows[uid], new_units[uid] = row, units
        entry = {"uid": uid, "title": title, "file": row["file"], "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                 "mst": row["mst"], "effective": row["effective"]}
        if old:
            report["replaced"].append({**entry, "pinned_mst": old.get("mst"), "pinned_effective": old.get("effective"),
                                       "pinned_articles": old.get("n_articles")})
        else:
            report["added"].append(entry)
        say(f"[overlay] {uid} {title}: {len(units)} units")
    # laws.jsonl: replaced rows in place, added rows at the end; the pinned rows are kept aside
    with (out / "overlay_replaced.jsonl").open("w", encoding="utf-8") as fh:
        for l in laws:
            if l["uid"] in new_rows:
                fh.write(json.dumps(l, ensure_ascii=False) + "\n")
    rows = [new_rows.pop(l["uid"], l) for l in laws] + list(new_rows.values())
    with (out / "laws.jsonl").open("w", encoding="utf-8") as fh:
        for l in rows:
            fh.write(json.dumps(l, ensure_ascii=False) + "\n")
    # units.jsonl: drop the units of the replaced laws, append the new ones
    replaced = set(new_units)
    tmp = out / "units.jsonl.overlay"
    with (out / "units.jsonl").open(encoding="utf-8") as src, tmp.open("w", encoding="utf-8") as dst:
        for line in src:
            if line[9:line.index('"', 9)].split(".")[0] not in replaced:
                dst.write(line)
        for units in new_units.values():
            for u in units:
                dst.write(json.dumps(u, ensure_ascii=False) + "\n")
    tmp.replace(out / "units.jsonl")
    (out / "overlay.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report
