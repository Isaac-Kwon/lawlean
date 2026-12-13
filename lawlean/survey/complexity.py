# SPDX-License-Identifier: Apache-2.0
"""PA2: drafting complexity per article, aggregated per law, ministry and promulgation year.

Per unit (article, paragraph, item, subitem) of units.jsonl, then folded into its article:
  sentence length     characters of each sentence of the unit's own text (spaces kept, tables skipped); a unit is
                      split at sentence-final '.', '?', '!' followed by white space or the end
  nesting depth       the unit's place in the uid: 조=1, 항=2, 호=3, 목=4 (an 호 directly under a 조 has depth 2)
  다만 / 이 경우 / 단서   occurrences of the three words
  parenthesis depth   deepest nesting of ( ) in the text
  「」 per sentence    pairs of 「」 divided by the sentences
  branch article      an article whose uid has a 제N조의M part (a `_` in the uid)
  deleted shell       an article marked deleted (a 삭제 stub)
Per law the pooled article values are aggregated; per ministry (first ministry of the law) and per year of the law's
latest 공포 date (the current version, not the first enactment) too, always split by in force at the pin.
The "most complex" ranking is the mean percentile rank of five article metrics (listed in SCORE_METRICS) over
live articles; it is a reading aid, not a legal measure.
"""
from __future__ import annotations

import re
from collections import defaultdict

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
TOP_N = 20
SCORE_METRICS = ("max_sentence_len", "max_depth", "dampi", "paren_depth", "quote_per_sentence")
RE_SENT = re.compile(r"(?<=[.?!])\s+")
RE_BOX = re.compile(r"[│┌┐└┘├┤┬┴┼─]")
RE_DAMPI = re.compile(r"다만")
RE_IGYEONGU = re.compile(r"이\s*경우")
RE_DANSEO = re.compile(r"단서")
RE_QUOTE = re.compile(r"「[^」]*」")
ART_COLS = ["uid", "article", "law_uid", "title", "force", "deleted", "branch", "n_units", "n_chars", "n_sentences",
            "max_sentence_len", "mean_sentence_len", "max_depth", "dampi", "igyeongu", "danseo", "paren_depth",
            "quotes", "quote_per_sentence"]
AGG = ("max_sentence_len", "mean_sentence_len", "max_depth", "dampi", "igyeongu", "danseo", "paren_depth", "quote_per_sentence")


def paren_depth(text: str) -> int:
    d = m = 0
    for ch in text:
        if ch in "(（":
            d += 1
            m = max(m, d)
        elif ch in ")）" and d:
            d -= 1
    return m


def sentences(text: str) -> list[str]:
    if RE_BOX.search(text):
        return []
    return [s for s in RE_SENT.split(text.strip()) if s.strip()]


def unit_depth(uid: str) -> int:
    return len(uid.split(".")) - 1


def fold(acc: dict, unit: dict) -> None:
    text = unit.get("text") or ""
    ss = sentences(text)
    lens = [len(s) for s in ss]
    acc["n_units"] += 1
    acc["n_chars"] += len(text)
    acc["n_sentences"] += len(ss)
    acc["sum_len"] += sum(lens)
    if lens:
        acc["max_sentence_len"] = max(acc["max_sentence_len"], max(lens))
    acc["max_depth"] = max(acc["max_depth"], unit_depth(unit["uid"]))
    acc["dampi"] += len(RE_DAMPI.findall(text))
    acc["igyeongu"] += len(RE_IGYEONGU.findall(text))
    acc["danseo"] += len(RE_DANSEO.findall(text))
    acc["paren_depth"] = max(acc["paren_depth"], paren_depth(text))
    acc["quotes"] += len(RE_QUOTE.findall(text))


def new_acc() -> dict:
    return defaultdict(int)


def article_rows(ctx: Ctx, laws: dict) -> list[dict]:
    accs: dict[str, dict] = {}
    titles: dict[str, str] = {}
    deleted: dict[str, bool] = {}
    n = 0
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        a = article_of(u["uid"])
        acc = accs.get(a)
        if acc is None:
            acc = accs[a] = new_acc()
        if u["kind"] == "article":
            titles[a] = u.get("title") or ""
            deleted[a] = bool(u.get("deleted"))
        fold(acc, u)
    rows = []
    for a, acc in accs.items():
        lw = laws.get(a.split(".")[0])
        if lw is None:
            continue
        ns = acc["n_sentences"]
        rows.append({
            "uid": a, "article": a, "law_uid": lw["uid"], "title": titles.get(a, ""), "force": lw["force"],
            "deleted": int(deleted.get(a, False)), "branch": int("_" in a.split(".")[1]),
            "n_units": acc["n_units"], "n_chars": acc["n_chars"], "n_sentences": ns,
            "max_sentence_len": acc["max_sentence_len"], "mean_sentence_len": round(acc["sum_len"] / ns, 2) if ns else 0,
            "max_depth": acc["max_depth"], "dampi": acc["dampi"], "igyeongu": acc["igyeongu"], "danseo": acc["danseo"],
            "paren_depth": acc["paren_depth"], "quotes": acc["quotes"],
            "quote_per_sentence": round(acc["quotes"] / ns, 4) if ns else 0})
    rows.sort(key=lambda r: r["uid"])
    return rows


def score(rows: list[dict]) -> dict[str, float]:
    """Mean percentile rank (0..1, ties share the mean rank) over SCORE_METRICS, for the live articles."""
    live = [r for r in rows if not r["deleted"]]
    pct = {r["uid"]: 0.0 for r in live}
    for m in SCORE_METRICS:
        vs = sorted(r[m] for r in live)
        first, last = {}, {}
        for i, v in enumerate(vs):
            first.setdefault(v, i)
            last[v] = i
        n = len(vs)
        for r in live:
            v = r[m]
            pct[r["uid"]] += ((first[v] + last[v]) / 2) / (n - 1) if n > 1 else 0
    return {k: v / len(SCORE_METRICS) for k, v in pct.items()}


def group_stats(rows: list[dict], keyf, laws: dict) -> list[dict]:
    g: dict = defaultdict(list)
    for r in rows:
        g[keyf(r)].append(r)
    out = []
    for key, rs in sorted(g.items()):
        live = [r for r in rs if not r["deleted"]]
        d = {"key": key[0] if isinstance(key, tuple) else key, "n_articles": len(rs), "n_live": len(live),
             "n_laws": len({r["law_uid"] for r in rs}), "deleted_shell_share": round(1 - len(live) / len(rs), 4),
             "branch_share": round(sum(r["branch"] for r in live) / len(live), 4) if live else None}
        if isinstance(key, tuple):
            d["force"] = key[1]
        for m in AGG:
            xs = [r[m] for r in live]
            ds = common.describe(xs)
            d[m + "_mean"] = ds.get("mean")
            d[m + "_p90"] = ds.get("p90")
        out.append(d)
    return out


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    rows = article_rows(ctx, laws)
    ctx.progress("aggregate", len(rows), len(rows))
    sc = score(rows)
    for r in rows:
        r["score"] = round(sc.get(r["uid"], 0.0), 5)
    cols = ART_COLS + ["score"]
    common.write_tsv(life.out("article_metrics.complexity.tsv"), cols, rows)

    # per law
    bylaw: dict[str, list] = defaultdict(list)
    for r in rows:
        bylaw[r["law_uid"]].append(r)
    lrows = []
    for uid, rs in sorted(bylaw.items()):
        lw = laws[uid]
        live = [r for r in rs if not r["deleted"]]
        d = {"uid": uid, "title": lw["title"], "kind": lw["kind"], "ministry": lw["ministry"], "force": lw["force"],
             "promulgated": lw["promulgated"], "n_articles": len(rs), "n_live": len(live),
             "branch_density": round(sum(r["branch"] for r in live) / len(live), 4) if live else None,
             "deleted_shell_share": round(1 - len(live) / len(rs), 4)}
        for m in AGG:
            xs = [r[m] for r in live]
            d[m + "_mean"] = round(sum(xs) / len(xs), 4) if xs else None
        d["max_sentence_len_p90"] = common.describe([r["max_sentence_len"] for r in live]).get("p90")
        lrows.append(d)
    lcols = ["uid", "title", "kind", "ministry", "force", "promulgated", "n_articles", "n_live", "branch_density",
             "deleted_shell_share", "max_sentence_len_p90"] + [m + "_mean" for m in AGG]
    common.write_tsv(life.out("law_metrics.complexity.tsv"), lcols, lrows)

    lawof = lambda r: laws[r["law_uid"]]
    gcols = ["key", "force", "n_laws", "n_articles", "n_live", "deleted_shell_share", "branch_share"] + [
        f"{m}_{s}" for m in AGG for s in ("mean", "p90")]
    common.write_tsv(life.out("by_ministry.tsv"), gcols,
                     group_stats(rows, lambda r: (lawof(r)["ministry"] or "(none)", r["force"]), laws))
    common.write_tsv(life.out("trend_by_year.tsv"), gcols,
                     group_stats(rows, lambda r: ((lawof(r)["promulgated"] or "")[:4] or "(none)", r["force"]), laws))

    live = [r for r in rows if not r["deleted"]]
    top = sorted(live, key=lambda r: (-r["score"], r["uid"]))[:TOP_N]
    common.write_tsv(life.out("top_articles.tsv"), ["rank", "law", "ministry"] + cols,
                     ({**r, "rank": i, "law": laws[r["law_uid"]]["title"], "ministry": laws[r["law_uid"]]["ministry"]}
                      for i, r in enumerate(top, 1)))

    # distributions: describe + histogram per metric and force status
    bins = {"max_sentence_len": [0, 50, 100, 200, 400, 800, 1600], "max_depth": [1, 2, 3, 4, 5],
            "dampi": [0, 1, 2, 3, 5, 10], "igyeongu": [0, 1, 2, 3, 5, 10], "danseo": [0, 1, 2, 3, 5],
            "paren_depth": [0, 1, 2, 3, 4], "quote_per_sentence": [0, 0.001, 0.25, 0.5, 1, 2]}
    dist = {}
    for m, edges in bins.items():
        dist[m] = {}
        for force in (IN_FORCE, LATER):
            xs = [r[m] for r in live if r["force"] == force]
            h = [0] * len(edges)
            for x in xs:
                i = max(i for i, e in enumerate(edges) if x >= e) if x >= edges[0] else 0
                h[i] += 1
            dist[m][force] = {**common.describe(xs), "bin_lower_edges": edges, "bin_counts": h}
    stats = {
        "seed": ctx.seed, "pinned_at": ctx.pinned_at, "articles": len(rows), "live_articles": len(live),
        "deleted_shells": len(rows) - len(live), "laws": len(lrows),
        "branch_articles": sum(r["branch"] for r in live),
        "by_force": {f: {"articles": sum(r["force"] == f for r in rows), "laws": len({r["law_uid"] for r in rows if r["force"] == f})}
                     for f in (IN_FORCE, LATER)},
        "distributions": dist, "score_metrics": list(SCORE_METRICS),
        "note": "year = year of the law's latest promulgation date (current version)"}
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"articles": len(rows), "live_articles": len(live), "laws": len(lrows), "deleted_shells": len(rows) - len(live)}
    return stats
