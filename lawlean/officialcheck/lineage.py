# SPDX-License-Identifier: Apache-2.0
"""Run-level lineage of an officialcheck / official_net analysis, written into summary.json under `lineage`: which law.go.kr
collection was read (directory name, targets, number and size of the files, sha256 of the file index `snapshot.jsonl`), which
corpus pins stand behind the graph files and the instruments read, and the real parameters of the run. Paths of the machine are
not written: the collection is named relative to the data directory."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEGALIZE, ADMRULE, ORDINANCE = "legalize-kr", "admrule-kr", "ordinance-kr"
# corpora a stage reads besides what its parameters say: the statutes of the graph run (laws.jsonl) are legalize-kr
READS = {
    "official_notice_delegation": (LEGALIZE, ADMRULE),
    "official_ordinance_delegation": (LEGALIZE, ORDINANCE),
    "official_annex_refs": (LEGALIZE, ADMRULE, ORDINANCE),
    "official_rule_pins": (LEGALIZE, ADMRULE, ORDINANCE),
    "official_ordinance_reasons": (),            # only the cached ordinance bodies of law.go.kr
    "official_rule_amendments": (),              # only the cached comparison answers of law.go.kr
    "official_amendment_content": (),
}
NOT_PARAMS = {"cache", "units", "graph", "dest", "runs", "data", "admrule", "plain", "no_tui", "item", "func"}


def corpus_pins(names) -> dict[str, dict]:
    lock = ROOT / "corpus.lock.json"
    if not lock.is_file():
        return {n: {"commit": None} for n in names}
    doc = json.loads(lock.read_text(encoding="utf-8"))
    by = {c["name"]: c for c in doc.get("corpora", [])}
    return {n: {"commit": (by.get(n) or {}).get("commit"), "tag": (by.get(n) or {}).get("tag"), "pinned_at": doc.get("pinned_at")}
            for n in names}


def params_of(a) -> dict:
    """The parameters of a run as strings, without the paths of this machine."""
    out = {}
    for k, v in sorted(vars(a).items()):
        if k in NOT_PARAMS or v in (None, False, "", [], ()):
            continue
        out[k] = v if isinstance(v, (int, float, list)) else str(v)
    return out


def collection_name(root: Path) -> str:
    root = Path(root)
    return f"{root.parent.name}/{root.name}" if root.parent.name == "collection" else root.name


def sha256_file(path: Path) -> str | None:
    p = Path(path)
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(stage: str, *, cache_root: Path, files: dict[str, tuple[int, str]], index_sha256: str | None, graph: Path | None,
          params: dict) -> dict:
    """`files`: {relative path: (bytes, sha256)} of the cache files read."""
    corpora = READS.get(stage, (LEGALIZE,))
    return {"collection": {"name": collection_name(cache_root), "targets": sorted({p.split("/")[0] for p in files}),
                           "files_read": len(files), "bytes_read": sum(s for s, _ in files.values()),
                           "index_file": "snapshot.jsonl", "index_sha256": index_sha256},
            "graph_laws_sha256": sha256_file(Path(graph) / "laws.jsonl") if graph and corpora else None,
            "corpora": corpus_pins(corpora), "params": params}
