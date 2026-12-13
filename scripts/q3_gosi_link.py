#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""PLAN Q3.1: link administrative rules (admrule-kr) to the statute provisions named as their legal basis.

Input: admrule-kr (read-only, pinned) and a full stage-01 output (laws.jsonl, units.jsonl) of the statutes.
Output (out/runs/<id>-q3_gosi_link/): links.jsonl (one citation per line), by_provision.tsv (statute uid ->
rules that rest on it), report.md.

Usage: python scripts/q3_gosi_link.py [--statutes <dir>] [--data <dir>] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.corpus.ids import make_uid, normalize_title  # noqa: E402
from lawlean.corpus.parse import split_frontmatter  # noqa: E402
from lawlean.quality import gosi  # noqa: E402
from lawlean.quality.runio import pins, workspace  # noqa: E402
from lawlean.quality.stagerun import stage_run, write_jsonl, write_text  # noqa: E402


def main() -> None:
    ws = workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=ws / "data")
    ap.add_argument("--statutes", type=Path, default=ws / "lawlean" / "out")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    laws_path, units_path = args.statutes / "laws.jsonl", args.statutes / "units.jsonl"
    corpora = pins(args.data, ("legalize-kr", "admrule-kr"))
    with stage_run(ws, "q3_gosi_link", {"limit": args.limit}, [laws_path, units_path], corpora) as sr:
        laws = [json.loads(x) for x in laws_path.open(encoding="utf-8")]
        index = gosi.law_index(laws)
        titles = {l["law_id"]: l["title"] for l in laws}

        unresolved: Counter = Counter()

        def resolve(name: str):
            lid = index.get(normalize_title(name))
            if lid is None:
                unresolved[name] += 1
            return lid

        repo = args.data / "admrule-kr"
        files = sorted(repo.rglob("본문.md"))
        if args.limit:
            files = files[: args.limit]
        links: list[dict] = []
        stats: Counter = Counter()
        for n, f in enumerate(files, 1):
            src = f.read_text(encoding="utf-8")
            try:
                meta, body = split_frontmatter(src)
            except Exception:  # noqa: BLE001  broken YAML: skip and count
                stats["unreadable"] += 1
                continue
            rid = str(meta.get("행정규칙ID") or "").strip() or "S" + str(meta.get("행정규칙일련번호", "")).strip()
            uid = f"R{rid}"
            stats["docs"] += 1
            sources = {b.source for b in gosi.basis_blocks(body)}
            stats["docs_with_declared_block"] += "declared" in sources
            stats["docs_with_purpose_sentence"] += "purpose" in sources
            found = gosi.extract(uid, body, resolve)
            for c in found:
                links.append({"rule": uid, "title": str(meta.get("행정규칙명", "")), "kind": meta.get("행정규칙종류"),
                              "file": f.relative_to(repo).as_posix(), **c})
            stats["docs_linked"] += any(c["dst"] for c in found)
            stats["docs_linked_to_article"] += any(c["dst"] and "." in c["dst"] for c in found)
            if n % 5000 == 0:
                print(f"{n}/{len(files)}", flush=True)

        # existence of cited provisions, and delegation wording in the cited article
        cited = {c["dst"] for c in links if c["dst"] and "." in c["dst"]}
        roots = {".".join(u.split(".")[:2]) for u in cited}
        units: set[str] = set()
        worded: set[str] = set()
        with units_path.open(encoding="utf-8") as fh:
            for line in fh:
                uid = line[9:line.index('"', 9)]
                units.add(uid)
                root = ".".join(uid.split(".")[:2])
                if root in roots and gosi.RE_DELEG_WORD.search(json.loads(line).get("text") or ""):
                    worded.add(root)
        for c in links:
            d = c["dst"]
            if not d or "." not in d:
                continue
            hit = gosi.nearest_existing(d, units)
            c["exists"] = hit == d
            if hit is None:
                stats["citations_article_missing"] += 1
            elif hit != d:
                stats["citations_subunit_missing"] += 1
            else:
                c["delegation_wording"] = ".".join(d.split(".")[:2]) in worded

        by_doc: dict[str, list[dict]] = defaultdict(list)
        for c in links:
            by_doc[c["rule"]].append(c)
        no_wording = [r for r, cs in by_doc.items()
                      if (arts := [c for c in cs if "delegation_wording" in c])
                      and not any(c["delegation_wording"] for c in arts)]
        stats["rules_no_delegation_wording_in_any_cited_article"] = len(no_wording)
        stats["citations"] = len(links)
        stats["citations_to_statute"] = sum(1 for c in links if c["dst"])
        stats["citations_to_article_or_below"] = sum(1 for c in links if c["dst"] and "." in c["dst"])

        write_jsonl(sr.output("links.jsonl", "gosi_links"), links)
        rev: dict[str, set[str]] = defaultdict(set)
        for c in links:
            if c["dst"]:
                rev[c["dst"]].add(c["rule"])
        write_text(sr.output("by_provision.tsv", "gosi_by_provision"),
                   ["provision\trules\trule_uids"] + [f"{k}\t{len(v)}\t{' '.join(sorted(v))}" for k, v in sorted(rev.items())])

        def show(c: dict) -> str:
            law = titles.get(c["dst"].split(".")[0][1:], c["law_name"]) if c["dst"] else c["law_name"]
            tail = "" if c.get("exists", True) else " (cited unit not found in the snapshot)"
            return f"- {c['source']} L{c['line']}: {law} `{c['dst']}` from \"{c['surface']}\"{tail}"

        noise = sorted({c["rule"] for c in links if "측정망" in c["title"] and ("소음" in c["title"] or "진동" in c["title"])})
        md = ["# Administrative rules linked to statute provisions (Q3.1)", "",
              "Citations in a declared basis block or in the purpose sentence. All items are review candidates.", "",
              "## Counts", ""] + [f"- {k}: {v}" for k, v in sorted(stats.items())]
        md += ["", "## Noise/vibration measurement network", ""]
        for r in noise:
            cs = by_doc[r]
            md += [f"### {cs[0]['title']} ({r}, {cs[0]['kind']})", f"`{cs[0]['file']}`", ""] + [show(c) for c in cs] + [""]
        md += ["", "## Most cited provisions", ""]
        top = sorted(((k, v) for k, v in rev.items() if "." in k), key=lambda kv: (-len(kv[1]), kv[0]))[:20]
        md += [f"- {titles.get(k.split('.')[0][1:], '?')} `{k}`: {len(v)} rules" for k, v in top]
        md += ["", "## Unresolved cited names (top 20; other notices and old names)", ""]
        md += [f"- {n}: {k}" for n, k in unresolved.most_common(20)]
        md += ["", "## Sample: rules whose cited articles have no delegation wording (review candidates)", ""]
        for r in no_wording[:: max(1, len(no_wording) // 15)][:15]:
            cs = [c for c in by_doc[r] if "delegation_wording" in c]
            md.append(f"- {cs[0]['title']} ({r}): " + ", ".join(f"`{c['dst']}`" for c in cs[:4]))
        write_text(sr.output("report.md", "report"), md)
        sr.counts = {"unit": "file", "total": len(files), "ok": stats["docs"], "failed": stats["unreadable"]}
        print(json.dumps(stats, ensure_ascii=False))
        print(sr.dir)


if __name__ == "__main__":
    main()
