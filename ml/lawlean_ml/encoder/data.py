# SPDX-License-Identifier: Apache-2.0
"""Build the classify dataset: weak labels from a recovered sym run, plus the gold articles.

  python -m lawlean_ml.encoder.data --run <batch-recover run> --lawlean-out <dir> --gold <lawlean gold dir>
                                    --pin-laws <laws.jsonl of the corpus pin> --to <dir outside this repo>

Exclusions: laws whose text in --lawlean-out has another MST than in --pin-laws and (from train/dev/test) the
gold laws. Only accepted answers give labels. Splits are by law.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from ..bridge import article_slots, repo, require_unsplit
from ..dataset import GOLD_LAWS, split_of
from ..load import Articles, sha256
from ..triage import units
from . import labels

SCHEMA = "lawlean-ml.classify/v1"
ROOT = Path(__file__).resolve().parents[2]


def jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def write_jsonl(path: Path, rows) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def classify_version(lawlean: Path) -> str:
    """Identity of the classify label schema (prompt + JSON schema of lawlean)."""
    h = hashlib.sha256()
    for rel in ("prompts/schemas/classify.json", "prompts/task_classify.md"):
        h.update((lawlean / rel).read_bytes().replace(b"\r\n", b"\n"))
    return "classify/" + h.hexdigest()


def render(law_title: str, law_id: str, article: dict) -> str:
    """Model input: law title, chapter path, article heading, then the article text."""
    path = " > ".join((article.get("path") or {}).values())
    head = article.get("label", "") + (f"({article['title']})" if article.get("title") else "")
    body = "\n".join(u["text"] for u in units(law_id, article) if u["text"])
    return "\n".join(x for x in (law_title, path, head, body) if x)


def row(arts: Articles, uid: str) -> dict | None:
    found = arts.get(uid)
    if not found:
        return None
    law_id, article = found
    law = uid.split(".")[0]
    slots = article_slots(law_id, article)
    return {"article": uid, "law": law, "title": article.get("title") or "",
            "chapter": " > ".join((article.get("path") or {}).values()),
            "text": render(arts.store.laws[law]["title"], law_id, article),
            "complexity": {"slots": len(slots), "provisos": sum(bool(s.get("proviso")) for s in slots)}}


def pin_differences(lawlean_out: Path, pin_laws: Path) -> set[str]:
    pin = {r["uid"]: r.get("mst") for r in jsonl(pin_laws)}
    return {r["uid"] for r in jsonl(lawlean_out / "laws.jsonl") if pin.get(r["uid"]) != r.get("mst")}


def build(run: Path, arts: Articles, excluded_laws: set[str]) -> tuple[list[dict], Counter]:
    c: Counter = Counter()
    best: dict[str, dict] = {}
    for path in sorted((run / "sym_run").glob("*/answers.jsonl")):
        for r in jsonl(path):
            c["answers"] += 1
            if r.get("ok") and isinstance(r.get("answer"), dict):
                require_unsplit(r["answer"], r["key"])
                best[r["key"]] = r["answer"]
    c["accepted_articles"] = len(best)
    rows = []
    for uid in sorted(best):
        law = uid.split(".")[0]
        if law in GOLD_LAWS:
            c["excluded_gold_law"] += 1
            continue
        if law in excluded_laws:
            c["excluded_pin"] += 1
            continue
        ex = row(arts, uid)
        if ex is None:
            c["no_article"] += 1
            continue
        kinds = labels.kinds_of_answer(best[uid])
        if not kinds:
            c["no_kinds"] += 1
            continue
        ex.update(split=split_of(law), kinds=sorted(kinds), needs_sym=labels.needs_sym(kinds),
                  category=labels.weak_category(ex["title"], ex["chapter"], kinds), source="weak")
        rows.append(ex)
    return rows, c


def gold_rows(gold: Path, arts: Articles) -> list[dict]:
    kinds = {r["key"]: set(r["gold"]["norm_kinds"]) for r in jsonl(gold / "ir.jsonl")}
    out = []
    for r in jsonl(gold / "classify.jsonl"):
        ex = row(arts, r["key"])
        if ex is None:
            raise SystemExit(f"gold article not found: {r['key']}")
        k = {x for x in kinds[r["key"]] if x in labels.KINDS}
        score = r["gold"].get("category_score_hand") or {}
        ex.update(split="gold", category=r["gold"]["category"], kinds=sorted(k), needs_sym=labels.needs_sym(k),
                  category_alt=score.get("alt") if score.get("ambiguous") else None, source="gold")
        out.append(ex)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("run", "lawlean-out", "gold", "pin-laws", "to"):
        ap.add_argument("--" + name, type=Path, required=True)
    a = ap.parse_args(argv)
    if a.to.resolve().is_relative_to(ROOT):
        sys.exit("datasets stay out of the repo")
    arts = Articles(a.lawlean_out)
    excluded = pin_differences(a.lawlean_out, a.pin_laws)
    rows, c = build(a.run, arts, excluded)
    a.to.mkdir(parents=True, exist_ok=True)
    splits = {}
    for split in ("train", "dev", "test", "gold"):
        part = gold_rows(a.gold, arts) if split == "gold" else [r for r in rows if r["split"] == split]
        p = a.to / f"{split}.jsonl"
        write_jsonl(p, part)
        splits[split] = {"examples": len(part), "sha256": sha256(p),
                         "category_labelled": sum(r["category"] is not None for r in part),
                         "needs_sym": sum(r["needs_sym"] for r in part),
                         "categories": dict(Counter(r["category"] for r in part))}
    info = {"schema": SCHEMA, "classify_version": classify_version(repo()), "run_id": a.run.name,
            "run_manifest_sha256": sha256(a.run / "manifest.json"), "excluded_laws_pin": len(excluded),
            "counts": dict(c), "splits": splits}
    (a.to / "dataset.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
