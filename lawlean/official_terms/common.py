# SPDX-License-Identifier: Apache-2.0
"""What the analyses of this package share: the sample per class, the English bodies and Korean pinned tables."""
from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

from lawlean.corpus import ids
from lawlean.llmops import lawgo, lawgo_net

from ..official_net.article_dates import article_uid, patch_view
from ..official_net.article_dates import emit as _emit
from ..official_net.common import SAMPLE, SEED, Board, Cache, MissingData, jsonl_write
from ..official_net.versions import digits

__all__ = ["Board", "Cache", "MissingData", "article_uid", "emit", "norm_term", "pinned", "english_latest", "as_items",
           "sample_by_class", "digits", "reservoir", "slug"]

DEFAULT_SAMPLE = 30


def norm_term(term: str) -> str:
    """A term as a comparison key: no spaces, quotes or brackets."""
    return re.sub(r"[\s\"'“”‘’「」『』()]+", "", str(term or ""))


def as_items(node) -> list[dict]:
    return [x for x in lawgo_net.rows_of(node) if isinstance(x, dict)]


def pinned(units: Path) -> tuple[dict[str, dict], dict[str, str]]:
    """({uid: law row}, {normalised title: uid}) of the pinned laws; the first uid of a title wins."""
    laws = lawgo.laws_of(units)
    by_title: dict[str, str] = {}
    for uid, d in laws.items():
        by_title.setdefault(ids.normalize_title(str(d.get("title", ""))), uid)
    return laws, by_title


def family_root(laws: dict[str, dict], uid: str) -> str:
    seen = set()
    while laws.get(uid, {}).get("parent_uid") in laws and uid not in seen:
        seen.add(uid)
        uid = laws[uid]["parent_uid"]
    return uid


def reservoir(keep: list, seen: int, item, n: int, rng: random.Random) -> None:
    """Algorithm R: `keep` holds a uniform sample of up to n of the `seen` items offered so far (seen counts `item`)."""
    if len(keep) < n:
        keep.append(item)
    else:
        j = rng.randrange(seen)
        if j < n:
            keep[j] = item


def sample_by_class(rows: list[dict], n: int, key: str = "class") -> list[dict]:
    """Up to n seeded rows of every class, in the order of the rows."""
    by: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[r[key]].append(i)
    pick: set[int] = set()
    for c in sorted(by):
        idx = by[c]
        pick.update(idx if len(idx) <= n else random.Random(f"{SEED}:{c}").sample(idx, n))
    return [rows[i] for i in sorted(pick)]


def emit(res, a, dest: Path, cache: Cache, rows: list[dict], columns: list[dict], counts: dict, method: list[str],
         meta: dict, chart: dict | None = None, extra: dict[str, list] | None = None, scope=None,
         sample_rows: list[dict] | None = None) -> None:
    """official_net's emit, with sample.jsonl holding up to `--sample` rows of every class (default 30)."""
    n = DEFAULT_SAMPLE if a.sample is None or a.sample < 0 else a.sample
    shim = SimpleNamespace(sample=0)
    _emit(res, shim, dest, cache, rows, columns, counts,
          [*method, f"`--sample N` writes up to N seeded rows of every class to sample.jsonl (default {DEFAULT_SAMPLE}); "
                    "`--laws` restricts the run to the named laws."], meta, chart, extra, scope=scope)
    if n:
        picked = sample_by_class(sample_rows if sample_rows is not None else rows, n)
        jsonl_write(Path(dest) / SAMPLE, picked)
        patch_view(dest, {"sample": len(picked)})
        p = Path(dest) / "summary.json"
        summary = json.loads(p.read_text(encoding="utf-8"))
        summary.update({"sample": len(picked), "sample_per_class": n, "sample_seed": SEED})
        p.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        readme = Path(dest) / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8") + f"\nsample.jsonl: {len(picked)} rows, up to {n} per class, "
                          f"seed {SEED}, for hand judgement.\n", encoding="utf-8", newline="\n")


def slug(text: str) -> str:
    """lower_snake ascii of an English phrase (a naming candidate, never a decision)."""
    words = re.findall(r"[A-Za-z][A-Za-z0-9]*", re.sub(r"\([^)]*\)", " ", text))
    return "_".join(w.lower() for w in words)[:60].strip("_")


def english_latest(cache: Cache, board: Board, laws: dict[str, dict], keep=lambda uid: True) -> dict[str, dict]:
    """{law uid: newest cached English version}: mst, announced (`ancYd`), title, `jos` [elaw Jo objects]. Needs elawList."""
    versions: dict[str, dict] = {}
    for d in cache.list_docs("elawList", board=board):
        if not (d.get("법령ID") and d.get("법령일련번호")):
            continue
        uid = lawgo_net.law_id(d["법령ID"])
        if uid not in laws or not keep(uid):
            continue
        v = {"mst": str(d["법령일련번호"]), "announced": digits(d.get("공포일자")), "title": str(d.get("법령명영문", ""))}
        if uid not in versions or (v["announced"], v["mst"]) > (versions[uid]["announced"], versions[uid]["mst"]):
            versions[uid] = v
    bodies = {f.stem: f for f in cache.files("elaw", "*.json")}
    out: dict[str, dict] = {}
    for i, (uid, v) in enumerate(sorted(versions.items())):
        f = bodies.get(v["mst"])
        doc = cache.load(f) if f else None
        law = (doc or {}).get("Law")
        if not isinstance(law, dict):
            continue
        info = law.get("InfSection") if isinstance(law.get("InfSection"), dict) else {}
        jo = law.get("JoSection")
        jos = as_items(jo.get("Jo")) if isinstance(jo, dict) else []
        out[uid] = {**v, "announced": digits(info.get("ancYd")) or v["announced"],
                    "title": str(info.get("lsNmEng") or v["title"]), "jos": jos}
        board.tick(i + 1, len(versions))
    return out
