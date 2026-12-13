#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build gold/ir.jsonl, gold/classify.jsonl and gold/refcheck.jsonl from the compact labels.

The ir labels are kept in the same compact format the model answers in (gold/ir.compact.jsonl, one row per
article, one norm per code slot). This script checks every label against the current slots
(lawlean/corpus/slots.py), expands it with lawlean/llm/irfmt.py into the full IR format and writes the scored files.
Re-run it after slots.py changes: rows whose slot count no longer matches are reported and written with
labeled=false so they are not scored until re-keyed.

  python gold/build_gold.py --out OUT        # OUT = output of 01/02 (needs units.jsonl, edges.jsonl)

[한국어]
압축 형식 라벨(gold/ir.compact.jsonl, 모델 답과 같은 형식, 슬롯마다 규범 하나)을 현재 슬롯 규칙으로 검사하고
irfmt 로 펼쳐 gold/ir.jsonl·classify.jsonl·refcheck.jsonl 을 만든다. slots.py 가 바뀌면 다시 돌린다:
슬롯 수가 안 맞는 줄은 보고하고 labeled=false 로 적어 채점에서 뺀다 (다시 맞춘 뒤 labeled 복구).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.llm import irfmt  # noqa: E402
from lawlean.corpus import slots as slots_mod  # noqa: E402
from lawlean.quality.evalmetrics import art_of, ids_in  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402

GOLD = ROOT / "gold"

# refcheck: decisions on the ambiguous / missing references the rule extractor flagged in the labeled laws.
# "전조" hits inside "안전조치" are extractor false positives: no reference at all → target null, not broken.
REFCHECK = [
    ("L011357.A28_12", "L011357.A28_12.P1.I2", "전조", None, False, "'안전조치' 안의 문자열 오탐: 참조 아님"),
    ("L011357.A28_8", "L011357.A28_8.P1.I4.S1", "전조", None, False, "'안전조치' 안의 문자열 오탐: 참조 아님"),
    ("L011357.A35_2", "L011357.A35_2.P2.I2", "전조", None, False, "'안전조치의무' 안의 문자열 오탐: 참조 아님"),
    ("L011357.A7_7", "L011357.A7_7.P2", "같은 법 제33조제5호", "L001719.A33.I5", False,
     "같은 문장 앞의 「국가공무원법」 제33조제2호를 받는다 (중간의 「채무자 회생 및 파산에 관한 법률」이 아님)"),
    ("L011468.A29_3", "L011468.A29_3.P4.I3", "전조", None, False, "'안전조치' 안의 문자열 오탐: 참조 아님"),
    ("L011468.A42_11", "L011468.A42_11.P1.I2.S1", "전조", None, False, "'안전조치의무' 안의 문자열 오탐: 참조 아님"),
    ("L011468.A42_2", "L011468.A42_2.P1.I1", "영 제3조제1항제1호가목", "L004958.A3.P1.I1.S1", False,
     "'같은 영' = 바로 앞의 「중소기업기본법 시행령」"),
    ("L011468.A42_3", "L011468.A42_3.P2", "전조", None, False, "'안전조치의무' 안의 문자열 오탐: 참조 아님"),
]


REVIEW_FIELDS = ("labeler", "labeler_original", "reviewed", "reviewer", "reviewed_at", "note")


def review_meta(r: dict) -> dict:
    """Provenance/review fields carried from the source row (viewer/review exports these).
    출처·검토 필드: 검토 화면이 내보내는 reviewed / reviewer / reviewed_at / labeler(human) / labeler_original 을 보존."""
    m = {"labeler": r.get("labeler", "claude-opus"), "reviewed": bool(r.get("reviewed", False)), "note": r.get("note", "")}
    for k in ("labeler_original", "reviewer", "reviewed_at"):
        if r.get(k):
            m[k] = r[k]
    return m


def expand_parts(key: str, parts: list | None, art) -> list | None:
    """Optional per-paragraph categories for articles with several roles (Isaac 2026-12-09).
    조문 안에 역할이 여럿이면 항 묶음마다 category 를 따로 단다. 모든 항을 정확히 한 번씩 덮어야 한다."""
    if not parts:
        return []
    from lawlean.llm.categories import CATEGORIES
    paras = [f"P{c['num']}" + (f"_{c['branch']}" if c.get("branch") else "")
             for c in art.get("children", []) if c.get("kind") == "paragraph"]
    seen = [u for p in parts for u in p["units"]]
    if sorted(seen) != sorted(paras) or any(p["category"] not in CATEGORIES for p in parts):
        return None
    return [{"units": [f"{key}.{u}" for u in p["units"]], "category": p["category"],
             **({"category_score": sc} if (sc := irfmt.scored(p["category"], p.get("cat2"), p.get("cs"))) else {})}
            for p in parts]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path, help="pipeline output dir (01/02)")
    args = ap.parse_args()
    store = Store(args.out)

    rows = [json.loads(x) for x in (GOLD / "ir.compact.jsonl").open(encoding="utf-8") if x.strip()]
    ir_out, cl_out, bad = [], [], []
    for r in rows:
        key, ans = r["key"], r["answer"]
        law = key.split(".")[0]
        art = dict(store.articles(law)).get(key)
        if art is None:
            bad.append((key, "article not found"))
            continue
        sl = slots_mod.article_slots(store.base(law), art)
        # per-norm notes are kept in the compact rows as "issues_" → moved to article issues
        raw = json.loads(json.dumps(ans))
        extra = [f"{n['slot']}: {n.pop('issues_')}" for n in raw["norms"] if "issues_" in n]
        raw["issues"] = list(raw.get("issues") or []) + extra
        full = irfmt.expand(key, raw, sl, store.unit_text)
        ok = bool(full.get("slots_ok"))
        units_ok = all(n["source"] == s["unit"] for n, s in zip(full["norms"], sl))
        if not (ok and units_ok):
            bad.append((key, f"slots {len(raw['norms'])} labeled vs {len(sl)} now"))
        parts = expand_parts(key, ans.get("parts"), art)
        if parts is None:
            bad.append((key, "parts do not cover every paragraph exactly once / bad category"))
        refs = sorted({art_of(x) for x in ids_in(full, ("refs",))} - {key})
        meta = {"key": key, "labeled": ok and units_ok, **review_meta(r)}
        # v3: category / category_parts are derived from norm roles by irfmt; the hand labels stay for comparison
        hand = {"category_hand": ans.get("category"),
                **({"category_score_hand": sc} if (sc := irfmt.scored(ans.get("category", ""), ans.get("cat2"), ans.get("cs"))) else {}),
                **({"category_parts_hand": parts} if parts else {})}
        ir_out.append({**meta, "task": "ir",
                       "gold": {"category": full["category"],
                                **({"category_parts": full["category_parts"]} if full.get("category_parts") else {}),
                                **({"role_profile": full["role_profile"]} if full.get("role_profile") else {}),
                                **hand,
                                "norm_kinds": sorted(n["kind"] for n in full["norms"]),
                                "refs": refs, "slots": [s["unit"] for s in sl], "ir": full}})
        cl_out.append({**meta, "task": "classify", "labeled": True,
                       "gold": {"category": full["category"], **hand,
                                "open_texture": full["open_texture"]}})

    # refcheck: the existing gold/refcheck.jsonl wins (it may hold human review); REFCHECK only seeds missing rows
    rc_path = GOLD / "refcheck.jsonl"
    existing = {json.loads(x)["key"]: json.loads(x) for x in rc_path.open(encoding="utf-8") if x.strip()} \
        if rc_path.exists() else {}
    seeded: dict[str, dict] = {}
    for key, src, surface, target, broken, reason in REFCHECK:
        row = seeded.setdefault(key, {"key": key, "task": "refcheck", "labeled": True, **review_meta({}),
                                      "gold": {"broken": {}, "decisions": []}})
        row["gold"]["broken"][surface] = broken
        row["gold"]["decisions"].append({"src": src, "surface": surface, "target": target,
                                         "broken": broken, "reason": reason})
    rc_out = {**seeded, **existing}

    for name, data in (("ir", ir_out), ("classify", cl_out), ("refcheck", list(rc_out.values()))):
        with (GOLD / f"{name}.jsonl").open("w", encoding="utf-8") as fh:
            for x in data:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
        print(f"gold/{name}.jsonl: {len(data)} rows")
    for k, why in bad:
        print(f"  ! {k}: {why} → labeled=false")


if __name__ == "__main__":
    main()
