# SPDX-License-Identifier: Apache-2.0
"""view.json and rows.jsonl of `lawgo reconcile` (LAWGO_ANALYSES A1): the network of law.go.kr against the graph."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from lawlean.platform import view

from .common import jsonl_write

CLASSES = {
    "api_only": ("law.go.kr has the link, the graph does not", "법제처에만 있는 연결"),
    "graph_only": ("the graph has the link, law.go.kr does not (for laws it was asked about)",
                   "그래프에만 있는 연결(응답이 있는 법령에 한함)"),
}
UNIT_TYPES = ("article", "article_pair")


def rows_of(diff: list[dict]) -> list[dict]:
    """One flat row per one-sided link: where it starts, what it points to."""
    out = []
    for d in diff:
        key = [str(x) for x in d["key"]]
        src, article, target, target_article = key[0], "", key[1], ""
        if d["level"] in UNIT_TYPES:
            article, target = key[1], key[2]
            target_article = key[3] if len(key) > 3 else ""
        out.append({"law": src, "uid": f"{src}.A{article}" if article else src, "type": d["type"], "level": d["level"],
                    "target": target, "target_article": target_article, "class": d["status"],
                    "api_position": ", ".join(p[0] for p in d.get("api_positions", [])[:3])})
    return out


def write(rd: Path, view_path: Path, diff: list[dict], link_counts: dict, both: int, laws: dict, targets: dict,
          graph: str) -> Path:
    """`view_path`: the view.json to write; `rd`, the reconcile output directory, is beside or below it."""
    rows = rows_of(diff)
    jsonl_write(rd / "rows.jsonl", rows)
    base = Path(view_path).parent
    sub = rd.relative_to(base).as_posix()
    prefix = "" if sub == "." else sub + "/"
    v = view.View("lawgo_reconcile", "law.go.kr network against the reference graph",
                  "법제처 연결망과 인용 그래프의 대조", summary=f"graph: {graph}",
                  labels=["review_candidates", "rule_based"])
    by_class = Counter(r["class"] for r in rows)
    v.step("laws", "Laws by law id, name and version", counts=dict(laws), title_ko="법령 ID, 이름, 버전 대조")
    v.step("links", "Links of both sides by type and level", title_ko="유형과 단위별 연결 대조",
           counts={"both": both, **by_class})
    v.step("targets", "Target articles of the graph's delegations", title_ko="위임의 대상 조문 대조",
           counts={k: n for k, n in targets.items() if isinstance(n, int)})
    v.output("rows", prefix + "rows.jsonl", "table", rows=len(rows), step="links")
    v.output("nodes_diff", prefix + "nodes_diff.jsonl", "table", step="laws", intermediate=True)
    v.output("edges_diff", prefix + "edges_diff.jsonl", "table", step="links", intermediate=True)
    v.output("target_articles", prefix + "target_articles.jsonl", "table", step="targets", intermediate=True)
    v.output("report", prefix + "report.md", "markdown")
    v.counts("counts", "Links by type, level and side",
             {f"{k}.{lv}.{st}": n for (k, lv, st), n in sorted(link_counts.items())}, title_ko="유형별 연결 건수",
             titles_ko={f"{k}.{lv}.{st}": f"{k} / {lv} / {'양쪽' if st == 'both' else CLASSES[st][1]}"
                        for k, lv, st in link_counts})
    cols = [view.col("uid", "Source", "unit_id", "출발 단위"), view.col("type", "Type", "text", "유형"),
            view.col("level", "Level", "text", "단위"), view.col("target", "Target", "text", "대상"),
            view.col("target_article", "Target article", "text", "대상 조"),
            view.col("class", "Side", "text", "한쪽"), view.col("api_position", "Place (API)", "text", "법제처 위치")]
    v.table("table", "One-sided links", "rows", cols,
            [{c["key"]: r[c["key"]] for c in cols} for r in rows[:view.PREVIEW_ROWS]], total=len(rows),
            labels=["review_candidates"], title_ko="한쪽에만 있는 연결")
    return v.write(base, Path(view_path).name)
