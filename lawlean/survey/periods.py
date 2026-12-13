# SPDX-License-Identifier: Apache-2.0
"""PA8: the same procedure with different periods.

Input: `legal/periods.jsonl` of a legal-checks run (stage 03d, reused as is) and the graph run's units. Each period of the
form "N일/주/개월/년 이내|안에" is attached to a procedure by the pinned noun table `vocab/procedure_nouns.tsv`:
the noun is looked for in the sentence of the period (inside the clause of the period only; the noun within 60 characters after the period phrase, the one nearest the predicate, is preferred, else the
nearest one within 15 characters before it that does not name the trigger event of the period; there is no fallback to the article title).
Only a deadline construction counts (role `deadline`, see classify_role): durations (이내로 한다, 기간이 N개월 이내인 경우), descriptors (최근 N개월 이내에 촬영한, 초과 N개월 이내, table bands) are separate roles left out of the distributions. Periods are normalised to days (week 7, month 30, year 365) so that laws compare.
A period followed by "의" or "에서" ("6개월 이내의 기간을 정하여 정지를 명할 수 있다", "1년 이내에서 ...") is a bound on the length of an
order or a measure, not the deadline of an act: role `bound`, kept in the item table, left out of the distributions.
Per procedure: the distribution (split by in force at the pin), and the outliers: a period outside
[Q1 - 1.5 IQR, Q3 + 1.5 IQR] of its procedure on the log scale, among procedures with at least MIN_N periods. Outliers are
review candidates: a different period may be intended. Periods in years are kept in the distribution but take no part in the
fences or the outliers: a year-long "이내" is mostly a validity or limitation period, not the deadline of an act. Open-texture periods ("지체 없이") are counted per procedure only.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
LEGAL_FILES = ("legal/periods.jsonl",)
NOUNS_FILE = Path(__file__).resolve().parents[2] / "vocab" / "procedure_nouns.tsv"
EXTRA_INPUTS = ("vocab/procedure_nouns.tsv",)
DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}
WITHIN = ("이내", "안에")        # "within N": the period of an act; the other phrases (이상, 이후 ...) are thresholds, not deadlines
MIN_N = 30
NEAR_AFTER, NEAR_BEFORE = 60, 15   # characters: the act of the period follows it closely ("30일 이내에 ... 신고하여야")
RE_SENT = re.compile(r"(?<=[다요])\.\s+|\n+")


def load_nouns(path: Path = NOUNS_FILE) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        rows.append(line.split("\t"))
    head, body = rows[0], rows[1:]
    out = [dict(zip(head, r)) for r in body]
    out.sort(key=lambda r: (-len(r["noun"]), r["noun"]))
    return out


def sentence_of(text: str, surface: str) -> tuple[str, int]:
    """(the sentence that holds the period phrase, offset of the phrase in it)."""
    i = text.find(surface)
    if i < 0:
        return text, 0
    pos = 0
    for part in RE_SENT.split(text):
        j = text.find(part, pos)
        if j <= i < j + len(part):
            return part, i - j
        pos = j + len(part)
    return text, i


RE_TRIGGER = re.compile(r"(?:날|때|일|달|해)(?:로)?부터")   # "<noun>을 받은 날부터": the noun names the event that starts the period, not the procedure
RE_CLAUSE_END = re.compile(r"(?:하며|하고|하되|이며|이고|으며|으나|하거나|이거나),?\s+|;\s*")


def clause_span(sentence: str, offset: int) -> tuple[int, int]:
    """(start, end) of the clause that holds `offset`: clauses end after 하며/하고/하되/... or a semicolon, so a period does
    not take the procedure noun of another clause of the same sentence."""
    start = 0
    for m in RE_CLAUSE_END.finditer(sentence):
        if m.end() <= offset:
            start = m.end()
        elif m.start() >= offset:
            return start, m.end()
    return start, len(sentence)


def find_procedure(sentence: str, offset: int, surface: str, nouns: list[dict]) -> tuple[str, str]:
    """-> (procedure, noun) from the clause of the period, or ("", "") when no table noun occurs in it."""
    end = offset + len(surface)
    c0, c1 = clause_span(sentence, offset)
    sentence = " " * c0 + sentence[c0:c1]
    hits = []                 # (start, noun row); longest nouns first so that 변경신고 hides 신고
    taken = [False] * len(sentence)
    for r in nouns:
        for m in re.finditer(re.escape(r["noun"]), sentence):
            if not any(taken[m.start():m.end()]):
                for k in range(m.start(), m.end()):
                    taken[k] = True
                hits.append((m.start(), r))
    after = sorted((s, r) for s, r in hits if end <= s <= end + NEAR_AFTER)
    if after:
        return after[-1][1]["procedure"], after[-1][1]["noun"]      # the noun nearest the predicate of the clause
    before = sorted(((offset - s, r) for s, r in hits if s < offset and offset - s <= NEAR_BEFORE
                     and not RE_TRIGGER.search(sentence[s:offset])), key=lambda x: (x[0], x[1]["noun"]))
    if before:
        return before[0][1]["procedure"], before[0][1]["noun"]
    return "", ""


RE_PARTICIPLE = re.compile(r"^에\s*(?:\S+\s+){0,2}(?:찍은|촬영한|발급된|발급받은|작성된|발행된|작성한|발행한)(?:\s|것)")   # "6개월 이내에 발급된 것", "3개월 이내에 찍은 사진"
RE_PRED_END = re.compile(r"(?:[가-힣]다[.\s]*$|[하해]야|수 있|하며|하고|하도록)")


def classify_role(sent: str, off: int, surface: str) -> str:
    """deadline: "...날부터 N일 이내에 <act>" with a predicate in the sentence. Other roles (left out of every distribution):
    bound (N일 이내의 / 에서: a measure bounded by a period), duration (이내로 한다, 기간이 N개월 이내인 경우), descriptor (최근 N개월 이내 촬영한,
    초과 N개월 이내, a band of a table: no 이내에 + predicate)."""
    end = off + len(surface)
    after = sent[end:end + 12]
    before = sent[max(0, off - 8):off]
    if after.startswith(("의", "에서")):
        return "bound"
    if after.startswith(("로", "으로", "인 ", "인,", "이며", "이고", "이다", "이 ")):
        return "duration"
    if re.search(r"(?:최근|초과|이상|미만|넘지|전후|지난|각각)\s*$", before):
        return "descriptor"
    if RE_PARTICIPLE.search(sent[end:end + 40]):
        return "descriptor"
    if not after.startswith(("에", "안에")):
        return "descriptor"
    if not RE_PRED_END.search(sent[end:]):
        return "descriptor"
    return "deadline"


def quartiles(xs: list[float]) -> tuple[float, float]:
    s = sorted(xs)
    q = lambda f: s[min(len(s) - 1, int(f * (len(s) - 1) + 0.5))]
    return q(0.25), q(0.75)


def fence(days: list[float]) -> tuple[float, float]:
    """Log-scale IQR fence (1.5 x) of a list of day counts."""
    q1, q3 = quartiles([math.log(x) for x in days])
    iqr = q3 - q1
    return math.exp(q1 - 1.5 * iqr), math.exp(q3 + 1.5 * iqr)


def mark(row: dict, bounds: tuple[float, float] | None) -> tuple[int, str]:
    """(outlier flag, side): only deadlines not given in years, for a procedure that has a fence."""
    if not bounds or row["role"] != "deadline" or row["unit"] == "year":
        return 0, ""
    if row["days"] < bounds[0] - 1e-9:
        return 1, "short"
    if row["days"] > bounds[1] + 1e-9:
        return 1, "long"
    return 0, ""


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    nouns = load_nouns()
    ctx.progress("periods")
    recs = list(common.jsonl(ctx.legal / "legal" / "periods.jsonl"))
    want = {r["src"] for r in recs}
    text, title = {}, {}
    n = 0
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        if u["kind"] == "article":
            title[u["uid"]] = u.get("title") or ""
        if u["uid"] in want:
            text[u["uid"]] = u.get("text") or ""
    items, open_tex, no_text = [], Counter(), 0
    for r in recs:
        uid = r["src"]
        lw = laws.get(law_of(uid))
        if not lw:
            continue
        t = text.get(uid)
        if t is None:
            no_text += 1
            continue
        sent, off = sentence_of(t, r["surface"])
        proc, noun = find_procedure(sent, off, r["surface"], nouns)
        how = "sentence" if proc else ""     # no fallback to the article title: it names another act as often as this one
        if r.get("open_texture"):
            open_tex[proc or "(none)"] += 1
            continue
        if r["phrase"] not in WITHIN:
            continue
        days = r["amount"] * DAYS[r["unit"]]
        role = classify_role(sent, off, r["surface"])
        items.append({"uid": uid, "article": article_of(uid), "law_uid": lw["uid"], "law": lw["title"], "law_kind": lw["kind"],
                      "ministry": lw["ministry"], "force": lw["force"], "procedure": proc, "noun": noun, "found_in": how, "role": role,
                      "amount": r["amount"], "unit": r["unit"], "days": days, "surface": r["surface"], "sentence": sent[:300]})
    items.sort(key=lambda r: (r["uid"], r["surface"], r["sentence"]))

    ctx.progress("outliers")
    byproc = defaultdict(list)
    for r in items:
        if r["procedure"] and r["role"] == "deadline":
            byproc[r["procedure"]].append(r)
    dist, bounds = [], {}
    for p, rs in sorted(byproc.items()):
        d = [x["days"] for x in rs]
        dd = [x["days"] for x in rs if x["unit"] != "year"]
        lo, hi = None, None
        if len(dd) >= MIN_N:
            q1, q3 = quartiles([math.log(x) for x in dd])
            iqr = q3 - q1
            lo, hi = math.exp(q1 - 1.5 * iqr), math.exp(q3 + 1.5 * iqr)
            bounds[p] = (lo, hi)
        c = Counter(d)
        row = {"procedure": p, "n": len(rs), "laws": len({x["law_uid"] for x in rs}),
               "n_in_force": sum(x["force"] == IN_FORCE for x in rs), "n_not_yet": sum(x["force"] == LATER for x in rs),
               **{k: v for k, v in common.describe(d).items() if k in ("p50", "p90", "max")},
               "min": min(d), "mode": c.most_common(1)[0][0], "mode_share": round(c.most_common(1)[0][1] / len(rs), 4),
               "lower_fence": round(lo, 2) if lo else None, "upper_fence": round(hi, 2) if hi else None,
               "open_texture": open_tex.get(p, 0),
               "top_values": " ".join(f"{k}:{v}" for k, v in c.most_common(6))}
        dist.append(row)
    for r in items:
        b = bounds.get(r["procedure"])
        r["outlier"] = int(bool(b) and r["role"] == "deadline" and r["unit"] != "year" and (r["days"] < b[0] - 1e-9 or r["days"] > b[1] + 1e-9))
        r["side"] = "" if not r["outlier"] else ("short" if r["days"] < b[0] else "long")
    cols = ["uid", "article", "law_uid", "law", "law_kind", "ministry", "force", "procedure", "noun", "found_in", "role", "amount",
            "unit", "days", "outlier", "side", "surface", "sentence"]
    common.write_tsv(life.out("periods.items.tsv"), cols, items)
    common.write_tsv(life.out("distribution.tsv"),
                     ["procedure", "n", "laws", "n_in_force", "n_not_yet", "min", "p50", "mode", "mode_share", "p90", "max",
                      "lower_fence", "upper_fence", "open_texture", "top_values"], dist)
    outs = [r for r in items if r["outlier"]]
    outs.sort(key=lambda r: (r["procedure"], -r["days"] if r["side"] == "long" else r["days"], r["uid"]))
    common.write_tsv(life.out("outliers.tsv"), cols, outs)

    bylaw = defaultdict(Counter)
    for r in items:
        c = bylaw[r["law_uid"]]
        c["n_periods"] += 1
        c["n_assigned"] += bool(r["procedure"]) and r["role"] == "deadline"
        c["n_outliers"] += r["outlier"]
    lrows = [{"uid": u, "title": laws[u]["title"], "kind": laws[u]["kind"], "ministry": laws[u]["ministry"],
              "force": laws[u]["force"], **{k: c.get(k, 0) for k in ("n_periods", "n_assigned", "n_outliers")},
              "outlier_share": round(c["n_outliers"] / c["n_assigned"], 4) if c["n_assigned"] else None}
             for u, c in sorted(bylaw.items())]
    common.write_tsv(life.out("law_metrics.procedure_periods.tsv"),
                     ["uid", "title", "kind", "ministry", "force", "n_periods", "n_assigned", "n_outliers", "outlier_share"], lrows)

    assigned = [r for r in items if r["procedure"] and r["role"] == "deadline"]
    # 30-row seeded samples: do the outliers hold (a different period for the same procedure), and does the noun fit
    samples = []
    for g, pool in (("outlier", outs), ("assigned", assigned),
                    ("unassigned", [r for r in items if not r["procedure"] and r["role"] == "deadline"])):
        rows = [{**r, "key": f"{r['uid']}|{r['surface']}|{r['sentence'][:30]}"} for r in pool]
        samples += common.merge_judgements(common.sample_rows(rows, "key", ctx.seed), ctx.judged, g)
    common.write_tsv(life.out("samples.tsv"), ["group", "key", "law", "uid", "article", "force", "procedure", "noun", "found_in",
                                                "days", "surface", "sentence", "verdict", "reason"], samples)

    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "periods_records": len(recs), "records_without_unit_text": no_text,
             "within_periods": len(items), "bound_periods": sum(r["role"] == "bound" for r in items), "roles": dict(Counter(r["role"] for r in items)), "assigned": len(assigned), "unassigned": sum(1 for r in items if r["role"] == "deadline") - len(assigned),
             "coverage": round(len(assigned) / max(1, sum(1 for r in items if r["role"] == "deadline")), 4),
             "coverage_by_force": {f: round(sum(1 for r in assigned if r["force"] == f) / max(1, sum(1 for r in items if r["force"] == f and r["role"] == "deadline")), 4)
                                   for f in (IN_FORCE, LATER)},
             "found_in": dict(Counter(r["found_in"] for r in items)),
             "procedures": len(dist), "procedures_with_outliers": len({r["procedure"] for r in outs}),
             "outliers": len(outs), "outliers_by_force": {f: sum(1 for r in outs if r["force"] == f) for f in (IN_FORCE, LATER)},
             "outliers_by_side": dict(Counter(r["side"] for r in outs)), "min_n": MIN_N,
             "open_texture_total": sum(open_tex.values()), "open_texture_unassigned": open_tex.get("(none)", 0),
             "nouns_in_table": len(nouns), "nouns_used": len({r["noun"] for r in assigned}),
             "nouns_unused": sorted({r["noun"] for r in nouns} - {r["noun"] for r in assigned}),
             "judged": common.judged_counts(samples)}
    common.write_json(life.out("stats.json"), stats)
    with_proc = [r for r in items if r["procedure"]]
    life.counts = {"periods": len(items), "assigned": len(assigned), "with_procedure_any_role": len(with_proc),
                   "with_procedure_unique_uids": len({r["uid"] for r in with_proc}), "procedures": len(dist), "outliers": len(outs)}
    life.descriptions = {
        "periods": "rows of periods.items.tsv: 이내/안에 periods of legal/periods.jsonl found in a unit text",
        "assigned": "rows of periods.items.tsv with role == deadline and a non-empty procedure column (the figure used for coverage and outliers)",
        "with_procedure_any_role": "rows of periods.items.tsv with a non-empty procedure column, whatever the role (deadline or bound)",
        "with_procedure_unique_uids": "distinct uid values among those rows (one unit can hold several periods)",
        "procedures": "rows of distribution.tsv", "outliers": "rows of outliers.tsv"}
    return stats
