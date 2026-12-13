# SPDX-License-Identifier: Apache-2.0
"""RE2: the per-actor obligation sheet.

For each law, the duties that are filings (신고, 허가, 등록, 보고, 제출 ...), grouped by the actor they are addressed
to. Per duty: the actor, the filing and who receives it, the deadline, the 별지 서식 (form) and the sanction for a
breach, each pointing to its unit. Everything is rule-based, so an actor taken from a relative clause ("허가를 받으려는
자"), inherited from the parent unit, or a sanction that is only linked through the article, is marked ``uncertain``.

Inputs: the graph run (units, laws, edges with attachments and basis edges), the extract_rules run (sanction records of
X1.1) and the pinned tables ``vocab/actors.tsv`` and ``vocab/filings.tsv``. Deadlines come from the 03d period rule
(``lawlean.graph.legal.periods``) applied to the duty unit; no adopted 03d run covers the graph run, so the same rule is
run here and the sheets say so in their lineage.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.graph import legal

from . import graphio, tables
from .graphio import Graph, art_of

RULE = "reader_obligations/1"
MAX_BASIS = 4          # forms of a lower article are linked only if it cites at most this many upper articles
VERBS = r"(?:하여야|해야|받아야)(?!\s*한다는)"
PARTICLE = r"(?:은|는|이|가|도|만|,| 또는| 및| 등)(?![가-힣])"
REL = re.compile(r"([^.,;()「」]{2,80}?(?:하려는|받으려는|하는|한|받은|있는|하고자 하는) (?:자|사람|법인|단체|사업자))" + PARTICLE)
SUBJ = re.compile(r"^(?:[①-⑳]|\d+\.|\(\d+\))?\s*([^,.()은는이가]{1,30}?)(?:은|는)\s")


class Tables:
    def __init__(self, actors: list[dict], filings: list[dict]):
        self.actors = actors
        self.filings = filings
        self.actor_re = []
        for a in sorted(actors, key=lambda r: -len(r["term"])):
            pre = r"[가-힣ㆍ]{0,24}" if a["match"] == "suffix" else r"(?<![가-힣])"
            self.actor_re.append((re.compile("(" + pre + re.escape(a["term"]) + ")" + PARTICLE), a))
        self.recipient_re = [(re.compile("(" + (r"[가-힣ㆍ]{0,24}" if a["match"] == "suffix" else r"(?<![가-힣])") + re.escape(a["term"]) +
                                         r")(?:에게|에(?=\s*(?:신고|제출|보고|등록|신청)))(?![가-힣])"), a) for a in sorted(actors, key=lambda r: -len(r["term"]))
                              if a["class"] in ("authority", "body")]
        self.filing_re = [(re.compile(re.escape(f["noun"]) + r"(?:을|를)?\s*" +
                                      (r"받아야" if f["kind"] in ("inspect", "designate") else VERBS)), f) for f in filings]

    def actor(self, text: str):
        """(label, row|None, kind) of the earliest actor in the first 120 characters; kind: table | clause | None."""
        head = text[:160]
        best = None
        for rx, row in self.actor_re:
            m = rx.search(head)
            if m and (best is None or m.start(1) < best[0]):
                best = (m.start(1), m.group(1), row, "table")
        m = REL.search(head)
        if m and (best is None or m.start(1) <= best[0]):
            best = (m.start(1), m.group(1).strip(), None, "clause")
        return (best[1], best[2], best[3]) if best else (None, None, None)

    def filings_in(self, text: str) -> list[dict]:
        found = []
        for rx, f in self.filing_re:
            m = rx.search(text)
            if m:
                found.append((m.start(), {"noun": f["noun"], "kind": f["kind"], "surface": text[max(0, m.start() - 6):m.end()].strip()}))
        return [x for _, x in sorted(found, key=lambda t: t[0])]

    def recipients(self, text: str) -> list[str]:
        out = []
        for rx, row in self.recipient_re:
            for m in rx.finditer(text):
                if m.group(1) not in out:
                    out.append(m.group(1))
        return out[:3]


def sanction_summary(s: dict) -> dict:
    won = max((a["won"] for a in s.get("amounts") or () if a.get("kind") == "won"), default=None)
    months = max((a["months"] for a in s.get("amounts") or () if a.get("kind") == "term"), default=None)
    return {"unit": s["unit"], "article": s["article"], "category": s.get("category"), "sorts": s.get("sorts"),
            "max_won": won, "max_prison_months": months, "mandatory": s.get("mandatory"), "imposer": s.get("imposer"),
            "rule": s.get("rule")}


class SanctionIndex:
    def __init__(self, path: Path):
        self.by_ref: dict[str, list[dict]] = defaultdict(list)
        self.by_art: dict[str, list[tuple[str, dict]]] = defaultdict(list)
        n = 0
        for s in graphio.jsonl(path):
            if s.get("status") != "decided":
                continue
            for r in (s.get("breach") or {}).get("refs") or ():
                uid = r.get("uid")
                if uid and art_of(uid):
                    self.by_ref[uid].append(s)
                    self.by_art[art_of(uid)].append((uid, s))
                    n += 1
        self.n = n

    def for_unit(self, uid: str) -> list[dict]:
        out, seen = [], set()
        for ref, s in self.by_art.get(art_of(uid), ()):
            if ref == uid:
                rel = "exact"
            elif uid.startswith(ref + "."):
                rel = "ancestor"           # the sanction cites the whole article or paragraph, not only this unit
            elif ref.startswith(uid + "."):
                rel = "descendant"
            else:
                continue
            key = (s["unit"], rel)
            if key in seen:
                continue
            seen.add(key)
            d = sanction_summary(s)
            d["match"] = rel
            if rel != "exact":
                d["uncertain"] = True
            out.append(d)
        return out


def forms_for(g: Graph, uid: str, art: str, lower_cache: dict, today: str) -> list[dict]:
    """별지 서식 references in the duty's article (this unit first) and in the lower articles that cite it as their basis."""
    out = []
    for e in g.attach.get(art, ()):
        out.append({"surface": e["surface"], "form": e.get("form"), "unit": e["src"], "law": e.get("dst_law"),
                    "where": "this unit" if e["src"] == uid or e["src"].startswith(uid + ".") else "same article"})
    if art not in lower_cache:
        lower_cache[art] = sorted({graphio.art_of(e.src) for e in g.rev.get(art, ()) if e.kind == "basis"})
    for la in lower_cache[art][:12]:
        # a lower article that cites many upper articles (a list of forms) says nothing about this one
        if len({graphio.art_of(e.dst) for e in g.fwd_basis.get(la, ())}) > MAX_BASIS:
            continue
        for e in g.attach.get(la, ()):
            out.append({"surface": e["surface"], "form": e.get("form"), "unit": e["src"], "law": e.get("dst_law"),
                        "where": f"lower article {la}"})
    out.sort(key=lambda f: (f["where"] != "this unit", f["where"] != "same article", f["unit"], f["surface"]))
    seen, res = set(), []
    for f in out:
        k = (f["surface"], f["law"])
        if k not in seen:
            seen.add(k)
            res.append(f)
    return res[:6]


def deadlines(text: str) -> list[dict]:
    out = []
    for p in legal.periods(text):
        out.append({k: v for k, v in p.items() if v is not None})
    return out[:4]


def process_article(g: Graph, tb: Tables, san: SanctionIndex, units: list[dict], lower_cache: dict, today: str,
                    unknown: Counter, ex: dict, cov: Counter) -> list[dict]:
    by_uid = {u["uid"]: u for u in units}
    art = art_of(units[0]["uid"])
    items = []
    for u in units:
        if u.get("deleted"):
            continue
        text = u.get("text") or ""
        fil = tb.filings_in(text)
        if not fil:
            continue
        cov["duty_units"] += 1
        label, row, kind = tb.actor(text)
        inherited = False
        if label is None:
            p = by_uid.get(u.get("parent"))
            while p is not None and label is None:
                label, row, kind = tb.actor(p.get("text") or "")
                inherited = label is not None
                p = by_uid.get(p.get("parent"))
        if label is None:
            m = SUBJ.match(re.sub(r"\([^)]*\)", "", text[:240]))
            subj = m.group(1).strip() if m else None
            if subj and not subj.startswith(("제", "다음", "이 법", "이 영", "이 규칙")):
                unknown[subj] += 1
                ex.setdefault(subj, u["uid"])
            else:
                pass
            label, row, kind = ("(subject not stated)" if not subj or subj.startswith(("제", "다음", "이 법", "이 영", "이 규칙")) else "(unknown)"), None, None
        phrase = label if kind == "clause" else None
        if kind == "clause":
            label = "(person described by a clause)"
        uncertain = label in ("(unknown)", "(subject not stated)") or inherited or kind == "clause"
        why = ("no actor of the table in the unit or its parents" if label in ("(unknown)", "(subject not stated)") else
               "inherited from the parent unit" if inherited else "relative clause, not a table actor" if kind == "clause" else None)
        cov["actor_" + ("nosubject" if label == "(subject not stated)" else "unknown" if label == "(unknown)" else "table" if kind == "table" else "clause")] += 1
        item = {"unit": u["uid"], "article": art, "label": graphio.article_label(g.laws.get(u["law_uid"], {}).get("title", ""), u["label_ko"]),
                "text": text[:200], "actor": label, "actor_class": row["class"] if row else "unknown",
                "filings": fil, "to": tb.recipients(text), "deadline": deadlines(text),
                "forms": forms_for(g, u["uid"], art, lower_cache, today), "sanctions": san.for_unit(u["uid"])}
        if phrase:
            item["actor_phrase"] = phrase
            item["actor_class"] = row["class"] if row else "private"
        if row:
            item["actor_group"] = row["group"]
        if uncertain:
            item["uncertain"] = True
            item["why"] = why
        items.append(item)
    return items


def build_sheet(g: Graph, law: str, items: list[dict], today: str, run_meta: dict) -> dict:
    l = g.laws[law]
    order = {"private": 0, "authority": 1, "body": 2, "unknown": 3}
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for it in items:
        groups[(it["actor"], it["actor_class"])].append(it)
    actors = [{"actor": a, "class": c, "n": len(v), "n_uncertain": sum(1 for x in v if x.get("uncertain")), "items": v}
              for (a, c), v in sorted(groups.items(), key=lambda kv: (order.get(kv[0][1], 9), -len(kv[1]), kv[0][0]))]
    return {"law": law, "title": l["title"], "kind": l.get("kind"), "effective": l["effective"], "later_text": l["effective"] > today,
            "n_items": len(items), "actors": actors, "lineage": run_meta}


def sheet_md(sh: dict) -> str:
    L = [f"# {sh['title']} — obligation sheet", "",
         "Review aid, not legal advice. Rule-based reading of the statute text; rows marked (?) are uncertain. "
         "Each row names its unit.", ""]
    if sh["later_text"]:
        L += [f"Text not yet in force at the reference date (effective {sh['effective']}).", ""]
    for a in sh["actors"]:
        L += [f"## {a['actor']} ({a['class']}; {a['n']} duties, {a['n_uncertain']} uncertain)", "",
              "| unit | filing | to | deadline | form | sanction for breach |", "|---|---|---|---|---|---|"]
        for it in a["items"]:
            fl = ", ".join(f["noun"] for f in it["filings"])
            dl = ", ".join(d["surface"] for d in it["deadline"])
            fm = ", ".join(f["surface"] + ("" if f["where"] == "this unit" else " (" + f["where"].replace("same article", "art.") + ")") for f in it["forms"][:3])
            sn = "; ".join(_sanc(s) for s in it["sanctions"][:2])
            mark = " (?)" if it.get("uncertain") else ""
            L.append(f"| {it['label']} `{it['unit']}`{mark} | {fl} | {', '.join(it['to'])} | {dl} | {fm} | {sn} |")
        L.append("")
    return "\n".join(L) + "\n"


def _sanc(s: dict) -> str:
    bits = [s.get("category") or "?"]
    if s.get("max_prison_months"):
        bits.append(f"징역 {s['max_prison_months']}개월 이하")
    if s.get("max_won"):
        bits.append(f"{s['max_won']:,}원 이하")
    return f"{' '.join(bits)} (`{s['unit']}`{', ?' if s.get('uncertain') else ''})"


def sheet_blocks(sh: dict) -> list:
    """Blocks for the docx writer: ("h1"|"h2"|"p", text) and ("table", rows)."""
    B = [("h1", f"{sh['title']} — obligation sheet"),
         ("p", "Review aid, not legal advice. Rule-based reading of the statute text; rows marked (?) are uncertain.")]
    for a in sh["actors"]:
        B.append(("h2", f"{a['actor']} ({a['class']}; {a['n']} duties)"))
        rows = [["unit", "filing", "to", "deadline", "form", "sanction for breach"]]
        for it in a["items"]:
            rows.append([f"{it['label']} {it['unit']}" + (" (?)" if it.get("uncertain") else ""),
                         ", ".join(f["noun"] for f in it["filings"]), ", ".join(it["to"]),
                         ", ".join(d["surface"] for d in it["deadline"]), ", ".join(f["surface"] for f in it["forms"][:3]),
                         "; ".join(_sanc(s) for s in it["sanctions"][:2])])
        B.append(("table", rows))
    return B


def run(cfg: dict, path_of, ctx: dict, progress) -> dict:
    from . import docx_min
    g = graphio.load_graph(cfg["graph"], progress, want=("ref", "attachment"))
    actors_p, filings_p = cfg["actors"], cfg["filings"]
    tb = Tables(tables.load_actors(actors_p), tables.load_filings(filings_p))
    san = SanctionIndex(cfg["extract_rules"] / "sanctions.jsonl")
    today = cfg["today"]
    laws = set(cfg["laws"]) if cfg.get("laws") else None
    meta = {"graph_run": g.run_id, "extract_rules_run": cfg["extract_rules"].name, "rule": RULE,
            "deadline_rule": "03d legal.periods applied to the duty unit (no adopted 03d run for this graph)",
            "tables": {"actors_sha256": tables.sha(actors_p), "filings_sha256": tables.sha(filings_p)}, "reference_date": today}
    out_dir = path_of("sheets")
    out_dir.mkdir(parents=True, exist_ok=True)
    jdir = path_of("obligations")
    jdir.mkdir(parents=True, exist_ok=True)
    unknown, ex, cov = Counter(), {}, Counter()
    stat = {"in_force": Counter(), "later_text": Counter()}
    lower_cache: dict = {}
    actor_counts: Counter = Counter()
    cur: list[dict] = []
    cur_art, cur_law, law_items = None, None, []
    n_lines = 0

    def flush_article():
        nonlocal law_items
        if cur and cur[0].get("kind"):
            law_items += process_article(g, tb, san, cur, lower_cache, today, unknown, ex, cov)

    def flush_law():
        nonlocal law_items
        if cur_law and law_items:
            sh = build_sheet(g, cur_law, law_items, today, meta)
            grp = "later_text" if sh["later_text"] else "in_force"
            s = stat[grp]
            s["laws_with_duties"] += 1
            s["duties"] += sh["n_items"]
            for it in law_items:
                s["with_deadline"] += bool(it["deadline"])
                s["with_form"] += bool(it["forms"])
                s["with_sanction"] += bool(it["sanctions"])
                s["uncertain"] += bool(it.get("uncertain"))
                actor_counts[(it["actor"], it["actor_class"])] += 1
            (jdir / f"{cur_law}.json").write_text(json.dumps(sh, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
            if cfg["export"] in ("md", "both"):
                (out_dir / f"{cur_law}.md").write_text(sheet_md(sh), encoding="utf-8", newline="\n")
            if cfg["export"] in ("docx", "both"):
                docx_min.write_docx(out_dir / f"{cur_law}.docx", sheet_blocks(sh))
        law_items = []

    with g.units_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            n_lines += 1
            if n_lines % 100000 == 0:
                progress({"phase": "units", "done": n_lines, "total": g.counts["units_lines"]})
            m = graphio.UID_AT.match(line.encode("utf-8")[:120])
            if not m:
                continue
            uid = m.group(1).decode("utf-8")
            a = art_of(uid)
            law = uid.split(".", 1)[0]
            if a != cur_art:
                flush_article()
                cur = []
                cur_art = a
                if law != cur_law:
                    flush_law()
                    cur_law = law if (laws is None or law in laws) else None
            if cur_law is None:
                continue
            cur.append(json.loads(line))
    flush_article()
    flush_law()
    total = cov["duty_units"]
    coverage = {"duty_units": total, "actor_table": cov["actor_table"], "actor_clause": cov["actor_clause"],
                "actor_unknown": cov["actor_unknown"], "actor_subject_not_stated": cov["actor_nosubject"],
                "share_table": round(cov["actor_table"] / total, 4) if total else None,
                "share_table_or_clause": round((cov["actor_table"] + cov["actor_clause"]) / total, 4) if total else None}
    unk = [{"subject": k, "units": v, "example": ex[k]} for k, v in sorted(unknown.items(), key=lambda kv: (-kv[1], kv[0]))]
    filings_count = Counter()
    top_actors = [{"actor": a, "class": c, "duties": n} for (a, c), n in sorted(actor_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:60]]
    stats = {"coverage": coverage, "unknown_actors_top": unk[:200], "n_unknown_subjects": len(unk), "by_status": {k: dict(v) for k, v in stat.items()},
             "top_actors": top_actors, "sanction_refs_indexed": san.n, "lineage": meta,
             "tables": {"actors": len(tb.actors), "filings": len(tb.filings)}}
    path_of("obligations_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    path_of("obligations_report.md").write_text(report_md(stats), encoding="utf-8", newline="\n")
    progress({"phase": "done", "done": 1, "total": 1})
    outs = ["obligations/", "sheets/", "obligations_stats.json", "obligations_report.md"]
    return {"counts": {"duty_units": total, "laws_with_duties": sum(v["laws_with_duties"] for v in stat.values()),
                       **{f"{k}_duties": v["duties"] for k, v in stat.items()}}, "stats": stats, "outputs": outs}


def report_md(st: dict) -> str:
    c = st["coverage"]
    L = ["# Per-actor obligation sheets (RE2)", "",
         "Review aid, not legal advice. Duties are filings found by rule; uncertain rows are marked in the sheets.", "",
         f"Duty units: {c['duty_units']:,}. Actor from the table: {c['actor_table']:,} ({c['share_table']}). "
         f"Actor from a relative clause: {c['actor_clause']:,}. Subject not stated in the unit or its parents: {c['actor_subject_not_stated']:,}. Unknown (subject not in the table): {c['actor_unknown']:,}. "
         f"Table or clause: {c['share_table_or_clause']}.", "", "## By in-force status", "",
         "| status | laws | duties | with deadline | with form | with sanction | uncertain |", "|---|---|---|---|---|---|---|"]
    for k, v in st["by_status"].items():
        L.append(f"| {k} | {v.get('laws_with_duties', 0):,} | {v.get('duties', 0):,} | {v.get('with_deadline', 0):,} | "
                 f"{v.get('with_form', 0):,} | {v.get('with_sanction', 0):,} | {v.get('uncertain', 0):,} |")
    L += ["", "## Unknown actors (subjects not in the table, top 30)", "", "| subject | units | example |", "|---|---|---|"]
    L += [f"| {u['subject']} | {u['units']} | `{u['example']}` |" for u in st["unknown_actors_top"][:30]]
    return "\n".join(L) + "\n"
