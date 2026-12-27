#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Trial of sym prompt versions on a labelled sample. No model is called: the packets are given to a runner.

  python scripts/ir_prompt_trial.py targets --run DIR --store MERGE_RUN     # labelled clauses of the stored answers
  python scripts/ir_prompt_trial.py sample  --run DIR --graph RUN [--seed S]  # DEV / TEST / EFFECT article lists
  python scripts/ir_prompt_trial.py packets --run DIR [--arms A1,A2,A3,D2,D3] # self-contained request files
  python scripts/ir_prompt_trial.py score   --run DIR [--arms ...]            # read the answer files and compare
  python scripts/ir_prompt_trial.py checksample --run DIR --graph RUN --prior R --confirm R --plan TSV  # targeted check
  python scripts/ir_prompt_trial.py sanctionsample --run DIR --graph RUN --prior R --confirm R --checked R --plan TSV
  python scripts/ir_prompt_trial.py checkrepair --run DIR --packet-dir D       # its one repair request per article
  python scripts/ir_prompt_trial.py checksheet  --run DIR                      # its blind reading sheet
  python scripts/ir_prompt_trial.py check   --run DIR                          # its pass conditions

DIR holds inputs/accepted.jsonl.gz (the accepted rows of the stored run). MERGE_RUN is an annot_merge run
(records.jsonl, disagreements.jsonl); RUN of --graph a graph run (laws.jsonl, parsed/, edges, terms). `targets` and
`sample` come before the prompt is written: the TEST list and its hash are fixed there. Arms: A0 the stored answers;
A1 prompts/task_sym.md on TEST; A2 task_sym_v2.md on TEST; A3 v2 with task_sym_effect.md on EFFECT; D2 v2 on DEV;
D3 v2 with the effect part on 10 DEV articles. Labels are never written into a packet. On a terminal a dashboard is
drawn (q stops); --plain prints status lines.
"""
from __future__ import annotations

import argparse
import copy
import csv
import gzip
import importlib.util
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import irscore, irscore_view, readings, store   # noqa: E402
from lawlean.llm.ollama import est_tokens                          # noqa: E402
from lawlean.llm.store import Store                                # noqa: E402
from lawlean.llmops import certainty as CT                         # noqa: E402
from lawlean.llmops import penalty_read                            # noqa: E402
from lawlean.llmops import prompt_trial as PT                      # noqa: E402
from lawlean.platform import atomicio                              # noqa: E402
from lawlean.quality import runio                                  # noqa: E402

PROMPTS = ROOT / "prompts"
ARMS = {"A1": ("task_sym.md", False, "TEST"), "A2": ("task_sym_v2.md", False, "TEST"),
        "A3": ("task_sym_v2.md", True, "EFFECT"), "D2": ("task_sym_v2.md", False, "DEV"),
        "D3": ("task_sym_v2.md", True, "DEV_EFFECT"),
        # the held-out run: B1 = sym/p3 on unrepaired packets, B2 = sym/p4 with the effect part on repaired packets,
        # B3 = sym/p4 without it on repaired packets (tells the cost of the effect part apart from the prompt change)
        "B1": ("task_sym_v2.md", False, "CONFIRM"), "B2": ("task_sym_v3.md", True, "CONFIRM"),
        "B3": ("task_sym_v3.md", False, "CONFIRM"),
        # B4, B5 = B2 with the alts part (other readings, open points, certainty, references), run twice
        "B4": ("task_sym_v3.md", True, "CONFIRM"), "B5": ("task_sym_v3.md", True, "CONFIRM"),
        # the targeted check of sym/p5 (sanctions across articles, overriding clauses): C1 = p5 with the effect part,
        # C2 = C1 with the alts part
        "C1": ("task_sym_v4.md", True, "CHECK"), "C2": ("task_sym_v4.md", True, "CHECK"),
        # the sanction check of sym/p6 (penalties per kind, levy form, holder of an effect), effect part v3
        "S1": ("task_sym_v5.md", True, "CHECK")}
REPAIRED = ("B2", "B3", "B4", "B5")   # arms whose packets come from sample/articles_repaired.jsonl
ALTS = ("B4", "B5", "C2")             # arms with the part prompts/task_sym_alts.md
CHECK_EFFECT = {"task_sym_v4.md": "task_sym_effect_v2.md", "task_sym_v5.md": "task_sym_effect_v3.md"}
# the sanction check: the rare kinds are filled first
SANCTION_QUOTA = {"levy": 4, "ratio": 4, "surcharge": 3, "confiscation": 3, "disqualification": 2, "custody_only": 3,
                  "fine_only": 2, "admin_fine": 3, "custody_money": 6, "holder": 10}
# the words an article needs before it is worth building for a stratum
SANCTION_WORDS = {"levy": r"(과태료|과징금|이행강제금)(은|는)[^.\"]*부과", "ratio": r"(100분의|\d\s?배)[^.\"]*(벌금|과태료|과징금)",
                  "surcharge": r"(과징금|이행강제금)[^.\"]*부과", "confiscation": r"몰수|추징", "disqualification": r"자격(정지|상실)",
                  "custody_only": r"징역|금고", "fine_only": r"벌금", "admin_fine": r"과태료", "custody_money": r"징역",
                  "holder": r"에게"}
CHECK_QUOTA = {"sanction": 20, "override": 8, "priority": 2, "cut": 10, "barred": 10, "marked": 5, "ordinary": 10}
TEST_QUOTA = {"no_power": 25, "no_right": 25, "power": 25, "prohibition": 25, "random": 20}
CONFIRM_QUOTA = {"no_power": 13, "no_right": 12, "power": 13, "prohibition": 12, "random": 10}
DEV_QUOTA = {"no_power": 6, "no_right": 6, "power": 6, "prohibition": 6, "random": 6}
EXCLUDED_LAWS = {"L011357"}           # gold law: the run gave it a hand-made lexicon
TARGET_COLS = ["key", "uid", "start", "end", "slot", "reading", "allowed", "tier", "labels", "stored"]


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def tsv(path: Path, cols: list[str], rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(cols)
    w.writerows([[str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols] for r in rows])
    atomicio.write_text(path, buf.getvalue())


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def accepted(run: Path, keys: set[str] | None = None) -> dict[str, dict]:
    out = {}
    with gzip.open(run / "inputs" / "accepted.jsonl.gz", "rt", encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            if keys is None or r["key"] in keys:
                out[r["key"]] = r                         # the last accepted row wins
    return out


def write_json(path: Path, obj) -> None:
    atomicio.write_text(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def cmd_targets(a, view) -> None:
    ws = runio.workspace()
    merge = Path(a.store)
    table = readings.load(drafts=True)
    recs = list(store.read_records(merge / store.RECORDS))
    disputed = {json.loads(x)["record"] for x in (merge / "disagreements.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()}
    recs, pending = PT.select_records(recs, disputed)
    view.say(f"{len(recs):,} records, {pending} spans wait for adjudication and are left out")
    answers = accepted(a.run)
    view.say(f"{len(answers):,} accepted answers")
    articles, _ = irscore.read_articles(ws / "data" / "legalize-kr", set(answers), a.workers,
                                        lambda d, t: view.step("parse corpus", d, t))
    res = irscore.score(recs, table, answers, articles, irscore.load_actors(ROOT / "vocab" / "actors.tsv"),
                        lambda d, t: view.step("join clauses", d, t))
    groups = irscore.group_labels(recs, table)
    rows = [r for r in res["clauses"] if r["status"] == "scored"]
    by_span = {k[:3]: g for k, g in groups.items()}
    out = []
    for r in rows:
        g = by_span[(r["uid"], r["start"], r["end"])]
        out.append({"key": r["article"], "uid": r["uid"], "start": r["start"], "end": r["end"], "slot": r["slot"],
                    "reading": r["reading"], "allowed": "|".join(sorted({k for x in g["rows"] for k in x["ir_kinds"].split("|")})),
                    "tier": "consensus" if "consensus" in r["tier"] else "single", "labels": r["labels"], "stored": r["ir"]})
    tsv(a.run / "inputs" / "targets.tsv", TARGET_COLS, out)
    write_json(a.run / "inputs" / "targets.json", {
        "clauses": len(out), "articles": len({r["key"] for r in out}), "spans_pending_left_out": pending,
        "accepted_answers": len(answers), "by_reading_tier": dict(sorted(Counter(f"{r['reading']}/{r['tier']}" for r in out).items()))})


def example_articles(laws: dict) -> set[str]:
    """Article keys cited by the examples of task_sym.md (they are never sampled)."""
    text = (PROMPTS / "task_sym.md").read_text(encoding="utf-8")
    by_title = {d.get("title", "").replace(" ", ""): uid for uid, d in laws.items() if d.get("corpus", "law") == "law"}
    out = set()
    for name, num, branch in re.findall(r"\(([^()\"]+?) 제(\d+)조(?:의(\d+))?", text):
        uid = by_title.get(name.replace(" ", ""))
        if uid:
            out.add(f"{uid}.A{num}" + (f"_{branch}" if branch else ""))
    return out


def builder(st, sym, base, stored: dict, repo: Path, max_slots: int, max_chars: int, split: bool = False):
    """(article(key) -> the sample entry of one article or None, the entries built, the skip counts). `split` gives the
    packet slots of two predicates or of a proviso power their own entries (ids like N3b); the check against the
    stored answer is made on the unsplit slots, whose ids the split keeps."""
    built: dict[str, dict] = {}
    skipped: Counter = Counter()
    parsed: dict[str, list] = {}

    def article(key: str) -> dict | None:
        law = key.split(".")[0]
        if key in built:
            return built[key]
        if law not in st.filter or key not in stored:
            skipped["outside_shortlist"] += 1
            return None
        art = dict(st.articles(law)).get(key)
        if art is None:
            skipped["not_in_graph"] += 1
            return None
        sl, packet = PT.user_packet(st, law, key, art, sym.hints, split)
        if not sl or len(sl) > max_slots or len(packet) > max_chars:
            skipped["too_long"] += 1
            return None
        if law not in parsed:
            got, _ = irscore.read_articles(repo, {k for k in stored if k.startswith(law + ".")})
            parsed[law] = got
        inst = parsed[law].get(key, [])
        entries, usable = irscore.index_article(stored[key], inst)
        if not usable or [(e["slot"], e["uid"]) for e in entries] != [(s["slot"], s["unit"]) for s in sl if not PT.is_added(s["slot"])]:
            skipped["slots_differ"] += 1
            return None
        by_slot = {s["slot"]: s for s in sl}
        cues = {}
        for e in entries:
            if by_slot[e["slot"]]["hint"] != "sanction":
                c = PT.effect_cues(e["text"][e["start"]:e["end"]])
                if c:
                    cues[e["slot"]] = {"cues": c, "clause": e["text"][e["start"]:e["end"]]}
        text = art.get("text", "") + json.dumps(art.get("children", []), ensure_ascii=False)
        lex = sym.lexicon_for([], base, text)              # round 0 of the stored run: no law vocabulary yet
        lex_text = sym.trial.lexicon_text([])
        if lex:
            lines = sym.trial.lexicon_text(lex).split("\n")[len(PT.CORE_ROLES):]
            lex_text += "\n### 이 조문에 나오는 기본 어휘 (이미 선언됨)\n" + "\n".join(lines)

        def walk(n):
            yield n.get("text") or ""
            for c in n.get("children") or []:
                yield from walk(c)
        full = "\n".join(walk(art))
        built[key] = {"key": key, "law": law, "slots": sl, "packet": packet, "lex": lex, "lexicon": lex_text,
                      "effect_slots": cues, "text": full}
        if split:            # where each slot's clause is, for the join with the labels, which predate the split
            hit = next(((lid, x) for lid, x in inst if [s["slot"] for s in irscore.slot_spans(lid, x, True)]
                        == [s["slot"] for s in sl]), None)
            if hit is None:
                skipped["split_spans_differ"] += 1
                del built[key]
                return None
            flags = {s["slot"]: s for s in sl}
            spans = [{"slot": s["slot"], "uid": s["uid"], "start": s["start"], "end": s["end"],
                      "clause": (s["text"] or "")[s["start"]:s["end"]].strip(),
                      "added": bool(flags[s["slot"]].get("added")),
                      "from_proviso": bool(flags[s["slot"]].get("from_proviso"))} for s in irscore.slot_spans(*hit, True)]
            built[key]["spans"] = spans
            built[key]["open_refs"] = CT.open_refs(st.edges_from(key))
            for s in spans:
                c = PT.effect_cues(s["clause"])
                if flags[s["slot"]]["hint"] != "sanction" and (s["added"] or s["slot"] in cues):
                    cues.pop(s["slot"], None)
                    if c:
                        cues[s["slot"]] = {"cues": c, "clause": s["clause"]}
        return built[key]

    return article, built, skipped


def cmd_sample(a, view) -> None:
    ws = runio.workspace()
    targets: dict[str, list[dict]] = defaultdict(list)
    for r in read_tsv(a.run / "inputs" / "targets.tsv"):
        if r["key"].split(".")[0] not in EXCLUDED_LAWS:
            targets[r["key"]].append(r)
    sym = load("sym_run", "13_sym_run.py")
    st = Store(Path(a.graph))
    shown = example_articles(st.laws)
    view.say(f"{len(targets):,} labelled articles; {len(shown)} articles cited by prompt examples are left out")
    pool = {s: {k: v for k, v in targets.items() if k not in shown and k.split(".")[0] in st.laws
                and PT.law_side(a.seed, k.split(".")[0], a.dev_share) == s} for s in ("DEV", "TEST")}
    orders = {s: {t: PT.stratum_order(a.seed, t, pool[s]) for t in PT.STRATA} for s in pool}
    st.filter = {k.split(".")[0] for s in orders for t, o in orders[s].items() for k in o[:400]}
    base = sym.load_base_vocab()
    stored = accepted(a.run, {k for s in orders for o in orders[s].values() for k in o[:400]})
    repo = ws / "data" / "legalize-kr"
    article, built, skipped = builder(st, sym, base, stored, repo, a.max_slots, a.max_chars)

    def fits(key):
        return article(key) is not None

    lists = {}
    for side, quota, cap in (("TEST", TEST_QUOTA, 3), ("DEV", DEV_QUOTA, 2)):
        if side == "DEV":        # the random share of DEV takes articles with an effect cue first, so 10 are there
            rough = {k for k in orders[side]["random"][:400] if fits(k) and built[k]["effect_slots"]}
            orders[side]["random"].sort(key=lambda k: k not in rough)
        lists[side] = PT.draw(orders[side], quota, fits, cap, set())
        view.say(f"{side}: {len(lists[side])} articles")
    cues = {k: sorted({c for v in b["effect_slots"].values() for c in v["cues"]}) for k, b in built.items()}
    lists["EFFECT"] = [(k, "effect") for k in PT.pick_effect(a.seed, [k for k, _ in lists["TEST"]], cues, 30)]
    lists["DEV_EFFECT"] = [(k, "effect") for k in PT.pick_effect(a.seed, [k for k, _ in lists["DEV"]], cues, 10)]
    out = a.run / "sample"
    out.mkdir(parents=True, exist_ok=True)
    chosen = {k for s in ("TEST", "DEV") for k, _ in lists[s]}
    for side, rows in lists.items():
        tsv(out / f"{side}.tsv", ["key", "stratum", "title", "slots", "labelled", "consensus", "effect_cues"],
            [{"key": k, "stratum": s, "title": st.laws[k.split('.')[0]].get("title"), "slots": len(built[k]["slots"]),
              "labelled": len(targets[k]), "consensus": sum(r["tier"] == "consensus" for r in targets[k]),
              "effect_cues": " ".join(cues[k])} for k, s in rows])
    atomicio.write_text(out / "articles.jsonl", "".join(json.dumps(built[k], ensure_ascii=False) + "\n" for k in sorted(chosen)))
    comp = {}
    for side in ("TEST", "DEV"):
        rows = [r for k, _ in lists[side] for r in targets[k]]
        comp[side] = {"articles": len(lists[side]), "laws": len({k.split('.')[0] for k, _ in lists[side]}),
                      "strata": dict(Counter(s for _, s in lists[side])),
                      "clauses_by_reading": dict(sorted(Counter(r["reading"] for r in rows).items())),
                      "clauses_by_reading_single_labeller": dict(sorted(Counter(r["reading"] for r in rows if r["tier"] == "single").items())),
                      "clauses": len(rows), "single_labeller": sum(r["tier"] == "single" for r in rows)}
    write_json(out / "sample.json", {
        "seed": a.seed, "dev_law_share": a.dev_share, "max_packet_chars": a.max_chars, "max_slots": a.max_slots,
        "composition": comp, "skipped_while_drawing": dict(skipped),
        "effect_articles": len(lists["EFFECT"]), "dev_effect_articles": len(lists["DEV_EFFECT"]),
        "sha256": {f.name: runio_sha(f) for f in sorted(out.glob("*.tsv"))} | {"articles.jsonl": runio_sha(out / "articles.jsonl")}})
    print(json.dumps(comp, ensure_ascii=False, indent=1))


def cmd_confirm(a, view) -> None:
    """A held-out sample: no law of the DEV or TEST lists of --prior, same strata, drawn and hashed on its own."""
    ws = runio.workspace()
    used = {r["key"].split(".")[0] for side in ("DEV", "TEST") for r in read_tsv(a.prior / "sample" / f"{side}.tsv")}
    targets: dict[str, list[dict]] = defaultdict(list)
    for r in read_tsv(a.run / "inputs" / "targets.tsv"):
        if r["key"].split(".")[0] not in EXCLUDED_LAWS | used:
            targets[r["key"]].append(r)
    sym = load("sym_run", "13_sym_run.py")
    st = Store(Path(a.graph))
    shown = example_articles(st.laws)
    pool = {k: v for k, v in targets.items() if k not in shown and k.split(".")[0] in st.laws}
    orders = {t: PT.stratum_order(a.seed, t, pool) for t in PT.STRATA}
    st.filter = {k.split(".")[0] for o in orders.values() for k in o[:400]}
    stored = accepted(a.run, {k for o in orders.values() for k in o[:400]})
    article, built, skipped = builder(st, sym, sym.load_base_vocab(), stored, ws / "data" / "legalize-kr",
                                      a.max_slots, a.max_chars)
    rows = PT.draw(orders, CONFIRM_QUOTA, lambda k: article(k) is not None, 3, set())
    cues = {k: sorted({c for v in built[k]["effect_slots"].values() for c in v["cues"]}) for k, _ in rows}
    out = a.run / "sample"
    out.mkdir(parents=True, exist_ok=True)
    tsv(out / "CONFIRM.tsv", ["key", "stratum", "title", "slots", "labelled", "consensus", "effect_cues"],
        [{"key": k, "stratum": s, "title": st.laws[k.split('.')[0]].get("title"), "slots": len(built[k]["slots"]),
          "labelled": len(targets[k]), "consensus": sum(r["tier"] == "consensus" for r in targets[k]),
          "effect_cues": " ".join(cues[k])} for k, s in rows])
    atomicio.write_text(out / "articles.jsonl", "".join(json.dumps(built[k], ensure_ascii=False) + "\n" for k in sorted(cues)))
    lab = [r for k, _ in rows for r in targets[k]]
    comp = {"articles": len(rows), "laws": len({k.split('.')[0] for k, _ in rows}), "laws_left_out_as_used": len(used),
            "strata": dict(Counter(s for _, s in rows)), "clauses": len(lab),
            "single_labeller": sum(r["tier"] == "single" for r in lab),
            "clauses_by_reading": dict(sorted(Counter(r["reading"] for r in lab).items()))}
    write_json(out / "sample.json", {"seed": a.seed, "max_packet_chars": a.max_chars, "max_slots": a.max_slots,
                                     "composition": {"CONFIRM": comp}, "skipped_while_drawing": dict(skipped),
                                     "sha256": {n: runio_sha(out / n) for n in ("CONFIRM.tsv", "articles.jsonl")}})
    print(json.dumps(comp, ensure_ascii=False, indent=1))


def runio_sha(p: Path) -> str:
    from lawlean.platform import runs
    return runs.sha256_file(p)


def articles_of(run: Path, name: str = "articles.jsonl") -> dict[str, dict]:
    return {r["key"]: r for r in map(json.loads, (run / "sample" / name).open(encoding="utf-8"))}


def arm_packets(run: Path, seed: str, arm: str, size: int = 5) -> list[list[str]]:
    """The same division in every arm: effect articles first, so that A3 and D3 are the first packets of their side."""
    if ARMS[arm][2] in ("CONFIRM", "CHECK"):
        keys = sorted((r["key"] for r in read_tsv(run / "sample" / f"{ARMS[arm][2]}.tsv")),
                      key=lambda k: PT.seeded(seed, "packet", k))
        return [keys[i:i + size] for i in range(0, len(keys), size)]
    side = "TEST" if ARMS[arm][2] in ("TEST", "EFFECT") else "DEV"
    eff = [r["key"] for r in read_tsv(run / "sample" / ("EFFECT.tsv" if side == "TEST" else "DEV_EFFECT.tsv"))]
    rest = [r["key"] for r in read_tsv(run / "sample" / f"{side}.tsv") if r["key"] not in eff]
    order = sorted(eff, key=lambda k: PT.seeded(seed, "packet", k))
    if ARMS[arm][2] in ("TEST", "DEV"):
        order += sorted(rest, key=lambda k: PT.seeded(seed, "packet", k))
    return [order[i:i + size] for i in range(0, len(order), size)]


HOW = """# How to run these packets

Each packet is one request to the model under test. One runner per packet.

1. Read only the one input file given to you (`<arm>/packet_NN.md`). Its instructions are the whole task.
2. Write only the one answers file named inside it (`<arm>/answers/packet_NN.jsonl`): UTF-8, one JSON object per
   line, one line per article of the packet ({lines}).
3. No other tool use: no search, no other file, no shell, no looking at other packets or answers.
4. Reply with one line saying the file is written.

Do not tell the runner anything about the purpose of the files.
"""


def units_of(law: str, art: dict) -> dict[str, str]:
    """uid -> the text of the unit with everything under it (parsed article nodes carry no uid of their own)."""
    nodes = list(irscore._nodes(law, art))
    return {uid: "\n".join(t for u, t in nodes if u == uid or u.startswith(uid + ".")) for uid, _ in nodes}


ARTICLE_REF = re.compile(r"제(\d+)조(?:의(\d+))?")
# the provision stands right before "에도 불구하고" ("제2항에 따른 권고에도 불구하고" names a fact, not a provision)
NAMED_OVERRIDE = re.compile(r"(?:제\d+조(?:의\d+)?|제\d+항|제\d+호(?:의\d+)?|[가-하]목|전항|전조)"
                            r"(?:\s?(?:본문|단서|전단|후단|각 호(?: 외의 부분)?(?: 본문| 단서)?|의 규정|의 개정규정))?에도 불구하고")
PRIORITY = re.compile(r"우선한다|우선하여 적용")
WORDS = {"sanction": re.compile("처한다|과태료|과징금|몰수|추징|부과한다"), "override": re.compile("불구하고"),
         "priority": re.compile("우선")}


def other_article(key: str, text: str) -> bool:
    own = key.split(".A", 1)[1]
    return any((m.group(1) + (f"_{m.group(2)}" if m.group(2) else "")) != own for m in ARTICLE_REF.finditer(text))


def check_strata(key: str, built: dict, units: dict) -> set[str]:
    sanction = [s for s in built["slots"] if s["hint"] == "sanction" or re.search("몰수|추징", s["tail"])]
    named = any(NAMED_OVERRIDE.search(units.get(s["unit"], "")) for s in built["slots"] if s["hint"] != "sanction")
    out = set()
    if any(other_article(key, units.get(s["unit"], "")) for s in sanction):
        out.add("sanction")
    if built["leads"]:
        out.add("cut")
    if built["marked"]:
        out.add("marked")
    if any(s in built["marked"] for s in built["cannot"]):
        out.add("barred")
    if not sanction:
        if named:
            out.add("override")
        elif PRIORITY.search(built["text"]):
            out.add("priority")
        elif "불구하고" not in built["text"] and "우선" not in built["text"]:
            out.add("ordinary")
    return out


def cmd_checksample(a, view) -> None:
    """The articles of the targeted check: drawn from the batch plan, no law of the DEV, TEST or CONFIRM lists."""
    used = {r["key"].split(".")[0] for run in (a.prior, a.confirm) for side in ("DEV", "TEST", "CONFIRM")
            if (run / "sample" / f"{side}.tsv").is_file() for r in read_tsv(run / "sample" / f"{side}.tsv")}
    ir_batch = load("ir_batch", "ir_batch.py")
    shown = example_articles(Store(Path(a.graph)).laws)
    plan = {r["article"]: r["law"] for r in read_tsv(a.plan)}
    pool = sorted((k for k, law in plan.items() if law not in used | EXCLUDED_LAWS and k not in shown),
                  key=lambda k: PT.seeded(a.seed, "check", k))
    step, taken, laws, got = 1000, [], set(), Counter()
    built, extra = {}, {}
    for start in range(0, len(pool), step):
        part = pool[start:start + step]
        b = ir_batch.Builder(Path(a.graph), {k: (plan[k], 1) for k in part}, False, True)
        for k in part:
            if all(got[s] >= n for s, n in CHECK_QUOTA.items()):
                break
            if plan[k] in laws:
                continue
            want = {s for s, n in CHECK_QUOTA.items() if got[s] < n}
            if want <= set(WORDS):                   # only rare classes left: look at the words before building
                law = plan[k]
                if law not in b.cache:
                    b.cache[law] = dict(b.store.articles(law)) if law in b.store.laws else {}
                if k not in b.cache[law] or not any(WORDS[s].search(json.dumps(b.cache[law][k], ensure_ascii=False))
                                                    for s in want):
                    continue
            e = b.one(k)
            if e is None or len(e["slots"]) > a.max_slots or len(e["packet"]) > a.max_chars:
                continue
            units = units_of(plan[k], b.cache[plan[k]][k])
            stratum = next((s for s, n in CHECK_QUOTA.items() if got[s] < n and s in check_strata(k, e, units)), None)
            if stratum is None:
                continue
            got[stratum] += 1
            laws.add(plan[k])
            taken.append((k, stratum))
            built[k] = dict(e, key=k, open_refs=CT.open_refs(b.store.edges_from(k)),
                            unit_text={s["unit"]: units.get(s["unit"], "") for s in e["slots"]})
        view.say(f"looked at {min(start + step, len(pool)):,} of {len(pool):,}: {dict(got)}")
        if all(got[s] >= n for s, n in CHECK_QUOTA.items()):
            break
    out = a.run / "sample"
    out.mkdir(parents=True, exist_ok=True)
    tsv(out / "CHECK.tsv", ["key", "stratum", "slots"],
        [{"key": k, "stratum": s, "slots": len(built[k]["slots"])} for k, s in taken])
    atomicio.write_text(out / "articles.jsonl", "".join(json.dumps(built[k], ensure_ascii=False) + "\n" for k in sorted(built)))
    write_json(out / "sample.json", {"seed": a.seed, "max_packet_chars": a.max_chars, "max_slots": a.max_slots,
                                     "strata": dict(got), "laws_left_out": len(used),
                                     "sha256": {n: runio_sha(out / n) for n in ("CHECK.tsv", "articles.jsonl")}})
    print(json.dumps(dict(got), ensure_ascii=False))


REF_ID = re.compile(r"@(?:breach|unlicensed)\[([^\]]+)\]")


def sanction_strata(built: dict) -> set[str]:
    out = set()
    for r in built["penalties"].values():
        if r.get("levy"):
            out.add("levy")
            continue
        kinds = {p["kind"] for p in r["penalties"]}
        custody = bool(kinds & {"징역", "금고", "구류", "사형", "무기징역", "무기금고"})
        if any("ratio" in p or p.get("unit") == "배" for p in r["penalties"]):
            out.add("ratio")
        if kinds & {"과징금", "이행강제금"}:
            out.add("surcharge")
        if kinds & {"몰수", "추징"}:
            out.add("confiscation")
        if kinds & {"자격정지", "자격상실"}:
            out.add("disqualification")
        if custody:
            out.add("custody_money" if "벌금" in kinds else "custody_only")
        elif "벌금" in kinds:
            out.add("fine_only")
        if "과태료" in kinds:
            out.add("admin_fine")
    # an effect whose holder the sentence states beside another party
    for s in built["slots"]:
        text = built["unit_text"].get(s["unit"], "")
        if (s["hint"] != "sanction" and {"cannot", "lapse", "reduction", "period"} & set(built["marked"].get(s["slot"], []))
                and "에게" in text and re.search(r"(자|사람|장|관)(은|는) ", text)):
            out.add("holder")
    return out


def cmd_sanctionsample(a, view) -> None:
    """The articles of the sanction check of sym/p6: new laws, filled by kind of sanction, plus articles whose effect
    has a stated holder."""
    used = {r["key"].split(".")[0] for run in (a.prior, a.confirm, a.checked)
            for side in ("DEV", "TEST", "CONFIRM", "CHECK")
            if (run / "sample" / f"{side}.tsv").is_file() for r in read_tsv(run / "sample" / f"{side}.tsv")}
    ir_batch = load("ir_batch", "ir_batch.py")
    shown = example_articles(Store(Path(a.graph)).laws)
    plan = {r["article"]: r["law"] for r in read_tsv(a.plan)}
    pool = sorted((k for k, law in plan.items() if law not in used | EXCLUDED_LAWS and k not in shown),
                  key=lambda k: PT.seeded(a.seed, "sanction", k))
    step, taken, laws, got = 1000, [], set(), Counter()
    built = {}
    full = lambda: all(got[s] >= n for s, n in SANCTION_QUOTA.items())
    for start in range(0, len(pool), step):
        part = pool[start:start + step]
        b = ir_batch.Builder(Path(a.graph), {k: (plan[k], 1) for k in part}, False, True, True)
        for k in part:
            if full():
                break
            law = plan[k]
            if law in laws:
                continue
            if law not in b.cache:
                b.cache[law] = dict(b.store.articles(law)) if law in b.store.laws else {}
            if k not in b.cache[law] or not any(re.search(SANCTION_WORDS[s], json.dumps(b.cache[law][k], ensure_ascii=False))
                                             for s, n in SANCTION_QUOTA.items() if got[s] < n):
                continue
            e = b.one(k)
            if e is None or len(e["slots"]) > a.max_slots or len(e["packet"]) > a.max_chars:
                continue
            units = units_of(law, b.cache[law][k])
            e = dict(e, key=k, open_refs=CT.open_refs(b.store.edges_from(k)),
                     unit_text={s["unit"]: units.get(s["unit"], "") for s in e["slots"]})
            strata = sanction_strata(e)
            stratum = next((s for s, n in SANCTION_QUOTA.items() if got[s] < n and s in strata), None)
            if stratum is None:
                continue
            got[stratum] += 1
            laws.add(law)
            taken.append((k, stratum))
            built[k] = e
        view.say(f"looked at {min(start + step, len(pool)):,} of {len(pool):,}: {dict(got)}")
        if full():
            break
    out = a.run / "sample"
    out.mkdir(parents=True, exist_ok=True)
    tsv(out / "CHECK.tsv", ["key", "stratum", "slots"],
        [{"key": k, "stratum": s, "slots": len(built[k]["slots"])} for k, s in taken])
    atomicio.write_text(out / "articles.jsonl", "".join(json.dumps(built[k], ensure_ascii=False) + "\n" for k in sorted(built)))
    write_json(out / "sample.json", {"seed": a.seed, "max_packet_chars": a.max_chars, "max_slots": a.max_slots,
                                     "strata": dict(got), "laws_left_out": len(used),
                                     "sha256": {n: runio_sha(out / n) for n in ("CHECK.tsv", "articles.jsonl")}})
    print(json.dumps(dict(got), ensure_ascii=False))


def check_one(trial, ans: dict | None, art: dict) -> dict:
    """The figures of one answer for the pass conditions of the targeted check."""
    out = {"answered": ans is not None, "rejected": True, "errors": ["no answer line"], "sanction_missing": [],
           "invented_breach": [], "top_trigger": [], "override_due": 0, "override_missing": [], "override_unknown_id": [],
           "marked": len(art["marked"]), "mark_missing": list(art["marked"]), "effect_none": [], "negation": [],
           "penalty_slots": len(art.get("penalties") or {}), "penalty_differs": []}
    if ans is None:
        return out
    v = PT.validate(trial, ans, art)
    errors = ([] if v["ok"] else v["errors"]) + PT.effect_problems(ans, art["text"])
    out.update(rejected=bool(errors), errors=errors, sanction_missing=PT.sanction_problems(ans, art),
               negation=PT.negation_problems(ans, art["cannot"]),
               penalty_differs=penalty_read.problems(ans, art),
               mark_missing=[x.split(":", 1)[0] for x in PT.mark_problems(ans, art["marked"])],
               effect_none=[n.get("slot") for n in ans.get("norms") or [] if isinstance(n, dict)
                            and n.get("effect") == "none" and n.get("slot") in art["marked"]])
    law, short = art["law"], art["key"].split(".", 1)[1]
    mine = {f"{short}.{s['slot']}" for s in art["slots"]}
    out["invented_breach"] = [r for r in REF_ID.findall(json.dumps(ans, ensure_ascii=False))
                              if r.removeprefix(law + ".") not in mine]
    out["top_trigger"] = [str(s.get("id")) for s in ans.get("sanctions") or []
                          if isinstance(s, dict) and str(s.get("trigger")).strip() == "⊤"]
    # a whole law the packet cites is shown as "→ L001773 ::": an id with no article part
    ids = CT.packet_ids(art["packet"]) | set(re.findall(r"→ (L\d+)\b", art["packet"]))
    norms = [n for n in ans.get("norms") or [] if isinstance(n, dict)]
    units = {s["slot"]: s["unit"] for s in art["slots"]}
    for unit, text in art["unit_text"].items():
        mine_ = [n for n in norms if units.get(n.get("slot")) == unit and not n.get("skip")]
        if mine_ and NAMED_OVERRIDE.search(text):
            out["override_due"] += 1
            if not any(n.get("overrides") for n in mine_):
                out["override_missing"].append(unit)
    out["override_unknown_id"] = [str(x) for n in norms for x in (n.get("overrides") or []) if x not in ids]
    return out


def repair_note(c: dict) -> list[str]:
    return c["errors"] * c["rejected"] + c["sanction_missing"] + c["negation"] + c["penalty_differs"] + [
        f'{s}: ⟨효과⟩ 표시 슬롯에 effect 가 없다 — 항목을 쓰거나 "effect":"none","effect_none":"이유"' for s in c["mark_missing"]]


def cmd_checkrepair(a, view) -> None:
    """The one repair request of each answer the validator sends back, as the batch step writes it: the same article
    with the problems and the previous answer. Packets go to arms/repairs.json."""
    trial = load("sym_trial", "sym_trial.py")
    system = (PROMPTS / "system_base.md").read_text(encoding="utf-8")
    index = json.loads((a.run / "arms" / "packets.json").read_text(encoding="utf-8"))
    arts, out = articles_of(a.run), {}
    base = a.packet_dir or a.run / "arms"
    for arm in [x for x in index if ARMS[x][2] == "CHECK"]:
        got = arm_answers(a.run, arm, index)[0]
        head, tail = PT.split_template((PROMPTS / ARMS[arm][0]).read_text(encoding="utf-8"), "\n\n".join(
            (PROMPTS / x).read_text(encoding="utf-8").rstrip()
            for x in [CHECK_EFFECT[ARMS[arm][0]]] + (["task_sym_alts.md"] if arm in ALTS else [])))
        todo = []
        for k in sorted(arts):
            errors = repair_note(check_one(trial, got.get(k), arts[k]))
            if not errors:
                continue
            note = "\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " + "\n- ".join(errors[:12])
            if k in got:
                note += "\n[이전 답]\n" + json.dumps(got[k], ensure_ascii=False)[:6000]
            refs = "\n" + CT.open_refs_block(arts[k]["open_refs"]) if arm in ALTS and arts[k]["open_refs"] else ""
            todo.append(dict(arts[k], packet=arts[k]["packet"] + refs + note))
        d = base / f"{arm}_repair"
        base.mkdir(parents=True, exist_ok=True)
        atomicio.write_text(base / "HOW.md", HOW.format(lines="a repair packet holds one article: one line"))
        (d / "answers").mkdir(parents=True, exist_ok=True)
        rows = []
        for i, art in enumerate(todo, 1):            # one article per request, as in the batch step
            p, ans = d / f"packet_{i:02d}.md", d / "answers" / f"packet_{i:02d}.jsonl"
            atomicio.write_text(p, PT.packet_text(system, head, tail, [art], ans.resolve().as_posix()))
            rows.append({"packet": p.resolve().as_posix(), "answers": ans.resolve().as_posix(), "articles": [art["key"]],
                         "sha256": runio_sha(p)})
        out[arm] = {"packets": rows}
        view.say(f"{arm}: {len(rows)} repair packets")
    write_json(a.run / "arms" / "repairs.json", out)


def check_answers(run: Path, arm: str, index: dict) -> tuple[dict, dict, list, list]:
    """(first answers, answers after the repair, bad lines, missing files): a repair line replaces the first one."""
    first, bad, missing = arm_answers(run, arm, index)
    final = dict(first)
    p = run / "arms" / "repairs.json"
    if p.is_file():
        rep = json.loads(p.read_text(encoding="utf-8"))
        if arm in rep and rep[arm]["packets"]:
            got, b, m = arm_answers(run, arm, rep)
            final.update(got)
            bad, missing = bad + b, missing + m
    return first, final, bad, missing


def cmd_check(a, view) -> None:
    """The pass conditions of the targeted check (README of the run)."""
    trial = load("sym_trial", "sym_trial.py")
    index = json.loads((a.run / "arms" / "packets.json").read_text(encoding="utf-8"))
    arts = articles_of(a.run)
    report, rows = {}, []
    for arm in [x for x in index if ARMS[x][2] == "CHECK"]:
        first, final, bad, missing = check_answers(a.run, arm, index)
        before = {k: check_one(trial, first.get(k), arts[k]) for k in sorted(arts)}
        each = {k: check_one(trial, final.get(k), arts[k]) for k in sorted(arts)}
        rows += [{"arm": arm, "key": k, "when": w, **v} for w, d in (("first", before), ("final", each)) for k, v in d.items()]
        total = lambda d, f: sum(len(v[f]) for v in d.values())
        marked = sum(v["marked"] for v in each.values())
        r = {"articles": len(each), "rejected_first": sum(v["rejected"] for v in before.values()),
             "rejected_final": sum(v["rejected"] for v in each.values()),
             "sanction_slots_without_entry": total(each, "sanction_missing"), "invented_breach": total(each, "invented_breach"),
             "top_trigger": total(each, "top_trigger"), "override_units": sum(v["override_due"] for v in each.values()),
             "override_missing": total(each, "override_missing"), "override_unknown_id": total(each, "override_unknown_id"),
             "marked_slots": marked, "marked_answered_first": marked - total(before, "mark_missing"),
             "marked_answered_final": marked - total(each, "mark_missing"), "marked_given_none": total(each, "effect_none"),
             "negation_first": total(before, "negation"), "negation_final": total(each, "negation"),
             "repair_packets_done": (a.run / "arms" / "repairs.json").is_file(), "bad_lines": bad, "missing_files": missing}
        if total(each, "penalty_differs") or any(v["penalty_slots"] for v in each.values()):
            read = sum(v["penalty_slots"] for v in each.values())
            r.update(penalty_slots_read=read, penalty_differs_first=total(before, "penalty_differs"),
                     penalty_differs_final=total(each, "penalty_differs"))
        r["pass"] = {"rejected": r["rejected_first"] <= 1,
                     "sanction_entries": r["sanction_slots_without_entry"] == 0,
                     "no_invented_breach": r["invented_breach"] == 0 and r["top_trigger"] == 0,
                     "overrides_in_field": r["override_missing"] <= 1 and r["override_unknown_id"] == 0,
                     "effects_on_marked": r["marked_answered_final"] >= 0.95 * marked}
        report[arm] = r
    out = a.run / "score"
    out.mkdir(exist_ok=True)
    write_json(out / "check.json", report)
    atomicio.write_text(out / "check.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(json.dumps(report, ensure_ascii=False, indent=1))


SANCTION_RULES = """## Sanction and holder columns (this sheet has one candidate, X)

- `sanction` (rows with `sanction`): judge the `sanction` entries of that slot's unit against the text (the lead sentence
  of a list counts for its items): `right` | `wrong` (an amount, term, kind or choice the text does not state) |
  `left_out` (the text states an amount, term or kind no entry has) | `no_entry`. A sentence about how a fine is levied
  is right as a `levy` entry without an amount.
- `holder` (rows with `effect` whose candidate has an effect entry): `right` | `wrong` (not the person who gains, loses
  or is bound) | `missing` (the text states one and the entry has none) | `none_stated`.
"""


CHECK_RULES = """# Reading rules (targeted check)

Two candidate conversions, X and Y, of each article, in random order. Judge each against the article text only; do not
open any other file of the run but this one and `verdicts.tsv`. One row per article, slot and candidate, only for the
slots listed in `verdicts.tsv`. The column `read` says what to judge for the slot: `meaning` (a sentence with
"수 없다 / 못한다", or a slot cut from the middle of a sentence), `effect` (a slot the request marked ⟨효과⟩), or both.

- `verdict` (rows with `meaning`): `complete` | `small_gap` | `kind_wrong` | `meaning_reversed` (the formula says the
  opposite or swaps the parties: a negation lost or added; the subject taken from the wrong part of the sentence).
- `effect` (rows with `effect`): `right` (the effect entry says what the sentence does) | `wrong` (an entry that says
  something else, or an entry where the sentence states no effect) | `missing` (the sentence states an effect and there
  is no entry: `"effect":"none"` counts as no entry) | `rightly_none` (`"effect":"none"` and the sentence states none).
  An effect: a bar, no authority or eligibility, a limit, a period, a reduction, lapsing or not lapsing, deeming,
  applying or transferring.
- `note`: a few words for every verdict other than `complete`, `right` and `rightly_none`.

Kind conventions: a numeric ceiling stated "수 없다" is prohibition; barring a claim or appeal, no legal effect, no
authority or no eligibility is constitutive (the act is then a predicate naming the bar); an act one can still do and is
then in breach is prohibition.
"""


def cmd_checksheet(a, view) -> None:
    """The blind reading sheet of the check, on the final answers; the X/Y map goes to DIR/sealed."""
    index = json.loads((a.run / "arms" / "packets.json").read_text(encoding="utf-8"))
    arts = articles_of(a.run)
    seed = json.loads((a.run / "sample" / "sample.json").read_text(encoding="utf-8"))["seed"]
    arms = [x for x in index if ARMS[x][2] == "CHECK"]
    answers = {arm: check_answers(a.run, arm, index)[1] for arm in arms}
    if (a.run / "read" / "verdicts.tsv").exists():
        raise SystemExit("verdicts.tsv exists, not overwritten")
    keep = ("slot", "skip", "kind", "vars", "subject", "cond", "act", "exempt", "alt", "overrides", "tgt", "tgt_class",
            "obj", "obj_class", "effect", "effect_none")        # p, alts, fit, weak, choices, refs and notes are left out

    def block(art, ans):
        if not ans:
            return "(no answer)\n"
        lines = []
        for n in ans.get("norms") or []:
            m = {k: n[k] for k in keep if n.get(k) not in (None, "", [])}
            if isinstance(m.get("effect"), list):
                m["effect"] = [{k: v for k, v in e.items() if k != "p"} if isinstance(e, dict) else e for e in m["effect"]]
            lines.append(json.dumps(m, ensure_ascii=False))
        for name in ("sanctions", "deemings"):
            lines += [name[:-1] + " " + json.dumps({k: v for k, v in x.items() if k not in ("p", "note")}, ensure_ascii=False)
                      for x in ans.get(name) or [] if isinstance(x, dict)]
        known = {v["name"] for v in art["lex"]}
        new = [v for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("name") not in known]
        if new:
            lines.append("new predicates: " + "; ".join(
                f"{v.get('name')}({v.get('arity')}, {v.get('kind')}): {v.get('gloss') or v.get('what') or v.get('phrase') or ''}"
                for v in new))
        return "```\n" + "\n".join(lines) + "\n```\n"

    penalties = any(a_.get("penalties") for a_ in arts.values())
    sheet, rows, mapping = [CHECK_RULES] + ([SANCTION_RULES] if penalties else []), [], []
    for k in sorted(arts, key=lambda k: PT.seeded(seed, "read", k)):
        art = arts[k]
        meaning = set(art["cannot"]) | set(art["leads"])
        punished = {s["slot"] for s in art["slots"] if s["hint"] == "sanction" or s["slot"] in art.get("penalties", {})} if penalties else set()
        look = [s for s in art["slots"] if s["slot"] in meaning | punished or s["slot"] in art["marked"]]
        if not look:
            continue
        order = sorted(arms, key=lambda x: PT.seeded(seed, "read-order", k, x))
        sheet.append(f"\n---\n\n## {k}\n\n```\n{art['text']}\n```\n\n{art['packet'][art['packet'].index('[규범 슬롯]'):].split(chr(10) + '[규칙 분해')[0]}")
        labels = "XY"[:len(arms)]
        for label, arm in zip(labels, order):
            sheet.append(f"\n### {label}\n{block(art, answers[arm].get(k))}")
            mapping.append({"key": k, "candidate": label, "arm": arm})
        rows += [{"key": k, "slot": s["slot"], "candidate": c,
                  "read": "+".join(["meaning"] * (s["slot"] in meaning) + ["effect"] * (s["slot"] in art["marked"])
                                  + ["sanction"] * (s["slot"] in punished))}
                 for s in look for c in labels]
    for d in ("read", "sealed"):
        (a.run / d).mkdir(exist_ok=True)
    atomicio.write_text(a.run / "read" / "sheet.md", "\n".join(sheet) + "\n")
    tsv(a.run / "read" / "verdicts.tsv", ["key", "slot", "candidate", "read", "verdict", "effect"]
        + (["sanction", "holder"] if penalties else []) + ["note"], rows)
    tsv(a.run / "sealed" / "read_map.tsv", ["key", "candidate", "arm"], mapping)
    view.say(f"{len(mapping) // len(arms)} articles, {len(rows)} rows")


def cmd_repair(a, view) -> None:
    """The same articles built again with the current code and split slots, for the arms with repaired packets."""
    ws = runio.workspace()
    keys = [r["key"] for r in read_tsv(a.run / "sample" / "CONFIRM.tsv")]
    sym = load("sym_run", "13_sym_run.py")
    st = Store(Path(a.graph))
    st.filter = {k.split(".")[0] for k in keys}
    article, built, skipped = builder(st, sym, sym.load_base_vocab(), accepted(a.run, set(keys)),
                                      ws / "data" / "legalize-kr", 99, 10**9, split=True)   # the list is fixed
    lost = [k for k in keys if article(k) is None]
    if lost:
        raise SystemExit(f"not built: {lost} {dict(skipped)}")
    p = a.run / "sample" / "articles_repaired.jsonl"
    atomicio.write_text(p, "".join(json.dumps(built[k], ensure_ascii=False) + "\n" for k in sorted(keys)))
    view.say(f"{len(keys)} articles rebuilt, {sum(PT.is_added(s['slot']) for k in keys for s in built[k]['slots'])} "
             f"slots added by splitting; sha256 {runio_sha(p)}")


def cmd_packets(a, view) -> None:
    system = (PROMPTS / "system_base.md").read_text(encoding="utf-8")
    seed = json.loads((a.run / "sample" / "sample.json").read_text(encoding="utf-8"))["seed"]
    arts = articles_of(a.run)
    index_p = a.run / "arms" / "packets.json"
    index = json.loads(index_p.read_text(encoding="utf-8")) if index_p.is_file() else {}
    base = a.packet_dir or a.run / "arms"
    base.mkdir(parents=True, exist_ok=True)
    index_p.parent.mkdir(parents=True, exist_ok=True)
    atomicio.write_text(base / "HOW.md", HOW.format(lines="five, or fewer in the last packet"))
    for arm in a.arms.split(","):
        name, effect, _ = ARMS[arm]
        use = articles_of(a.run, "articles_repaired.jsonl") if arm in REPAIRED else arts
        part = CHECK_EFFECT.get(name, "task_sym_effect.md")
        parts = ([part] if effect else []) + (["task_sym_alts.md"] if arm in ALTS else [])
        head, tail = PT.split_template((PROMPTS / name).read_text(encoding="utf-8"),
                                       "\n\n".join((PROMPTS / x).read_text(encoding="utf-8").rstrip() for x in parts))
        d = base / arm
        (d / "answers").mkdir(parents=True, exist_ok=True)
        if arm in ALTS:                  # the unsettled references are listed for these arms only
            use = {k: dict(v, packet=v["packet"] + ("\n" + CT.open_refs_block(v["open_refs"]) if v["open_refs"] else ""))
                   for k, v in use.items()}
        rows = []
        for i, keys in enumerate(arm_packets(a.run, seed, arm), 1):
            p, ans = d / f"packet_{i:02d}.md", d / "answers" / f"packet_{i:02d}.jsonl"
            text = PT.packet_text(system, head, tail, [use[k] for k in keys], ans.resolve().as_posix())
            atomicio.write_text(p, text)
            rows.append({"packet": p.resolve().as_posix(), "answers": ans.resolve().as_posix(), "articles": keys,
                         "chars": len(text), "est_tokens": est_tokens(text), "sha256": runio_sha(p)})
        index[arm] = {"prompt": name, "effect_part": effect, "alts_part": arm in ALTS, "packets": rows}
        view.say(f"{arm}: {len(rows)} packets, ~{sum(r['est_tokens'] for r in rows):,} input tokens")
    write_json(index_p, index)


def score_dir(run: Path, leave_out: str) -> Path:
    return run / ("score_without_" + "_".join(f"{int(x):02d}" for x in leave_out.split(",")) if leave_out else "score")


def kept(index: dict, arm: str, leave_out: str) -> list[dict]:
    """The packets of an arm that are scored: --leave-out drops the same packet numbers in every arm."""
    gone = {f"packet_{int(x):02d}.md" for x in leave_out.split(",")} if leave_out else set()
    return [p for p in index[arm]["packets"] if Path(p["packet"]).name not in gone]


def arm_answers(run: Path, arm: str, index: dict, leave_out: str = "") -> tuple[dict, list, list]:
    got, bad, missing = {}, [], []
    for p in kept(index, arm, leave_out):
        f = Path(p["answers"])
        if not f.is_file():
            missing.append(f.name)
            continue
        ans, b = PT.read_answers(f.read_text(encoding="utf-8-sig"))
        got.update({k: v for k, v in ans.items() if k in p["articles"]})
        bad += [f"{f.name}: {x}" for x in b]
    return got, bad, missing


def cmd_score(a, view) -> None:
    trial = load("sym_trial", "sym_trial.py")
    index = json.loads((a.run / "arms" / "packets.json").read_text(encoding="utf-8"))
    arts = articles_of(a.run)
    held = (a.run / "sample" / "CONFIRM.tsv").is_file()
    repaired = articles_of(a.run, "articles_repaired.jsonl") if (a.run / "sample" / "articles_repaired.jsonl").is_file() else {}
    targets = [r for r in read_tsv(a.run / "inputs" / "targets.tsv") if r["key"] in arts]
    stored = {k: r["answer"] for k, r in accepted(a.run, set(arts)).items()}
    answers = {"A0": stored}
    scope = {"A0": set(arts)}
    valid: dict[str, dict] = {}
    problems = {}
    for arm in [x for x in a.arms.split(",") if x in index]:
        got, bad, missing = arm_answers(a.run, arm, index, a.leave_out)
        keys = {k for p in kept(index, arm, a.leave_out) for k in p["articles"] if Path(p["answers"]).is_file()}
        if not keys:
            continue
        answers[arm], scope[arm] = got, keys
        valid[arm] = {}
        use = repaired if arm in REPAIRED else arts
        for i, k in enumerate(sorted(keys), 1):
            valid[arm][k] = PT.validate(trial, got[k], use[k]) if k in got else {"ok": False, "strict": False, "errors": ["no answer line"]}
            view.step(f"validate {arm}", i, len(keys))
        problems[arm] = {"bad_lines": bad, "missing_files": missing}
    out = score_dir(a.run, a.leave_out)
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for t in targets:
        r = dict(t, side="CONFIRM" if held else
                 "DEV" if any(t["key"] == x["key"] for x in read_tsv_cached(a.run / "sample" / "DEV.tsv")) else "TEST")
        for arm in answers:
            if t["key"] in scope[arm]:
                slot = t["slot"]
                if arm in REPAIRED:
                    slot = PT.remap(repaired[t["key"]]["spans"], t["uid"], int(t["start"]), int(t["end"])) or slot
                    r[f"{arm}_slot"] = slot
                got = PT.outcome(answers[arm].get(t["key"]), slot)
                r[arm], r[f"{arm}_ok"] = got, int(PT.correct(got, t["reading"], t["allowed"]))
        rows.append(r)
    arms = list(answers)
    tsv(out / "clauses.tsv", ["side", *TARGET_COLS,
                              *[c for x in arms for c in ((f"{x}_slot",) if x in REPAIRED else ()) + (x, f"{x}_ok")]], rows)

    summary: dict = {"arms": {}, "paired": {}, "parse": {}, "effect": {}, "problems": problems}
    groups = {"main": PT.MAIN_READINGS} | {r: (r,) for r in sorted({t["reading"] for t in targets})}
    sides = ("CONFIRM",) if held else ("TEST", "DEV")
    for side in sides:
        for arm in arms:
            for g, rs in groups.items():
                for tier in ("all", "consensus"):
                    sel = [r for r in rows if r["side"] == side and r["reading"] in rs and f"{arm}_ok" in r
                           and (tier == "all" or r["tier"] == "consensus")]
                    if sel:
                        k = sum(r[f"{arm}_ok"] for r in sel)
                        summary["arms"][f"{side} {arm} {g} {tier}"] = {
                            "correct": k, "n": len(sel), "share": round(k / len(sel), 4),
                            "wilson95": [round(x, 4) for x in PT.wilson(k, len(sel))],
                            "given": dict(Counter(r[arm] for r in sel).most_common())}
        for first, second in (("A0", "A1"), ("A1", "A2"), ("A0", "A2"), ("A2", "A3"), ("A1", "A3"), ("A0", "D2"), ("D2", "D3"),
                              ("A0", "B1"), ("B1", "B2"), ("B1", "B3"), ("B3", "B2"), ("B2", "B4"), ("B1", "B4"), ("B2", "B5"), ("B4", "B5")):
            for g, rs in groups.items():
                for tier in ("all", "consensus"):
                    pairs = [(bool(r[f"{first}_ok"]), bool(r[f"{second}_ok"])) for r in rows
                             if r["side"] == side and r["reading"] in rs and f"{first}_ok" in r and f"{second}_ok" in r
                             and (tier == "all" or r["tier"] == "consensus")]
                    if pairs:
                        summary["paired"][f"{side} {first}-{second} {g} {tier}"] = PT.mcnemar(pairs)
    for arm in valid:
        n = len(valid[arm])
        for mode in ("ok", "strict"):
            k = sum(v[mode] for v in valid[arm].values())
            summary["parse"][f"{arm} {'accepted' if mode == 'ok' else 'without_repair'}"] = {
                "passed": k, "n": n, "share": round(k / n, 4), "wilson95": [round(x, 4) for x in PT.wilson(k, n)]}
    atomicio.write_text(out / "errors.jsonl", "".join(json.dumps({"arm": arm, "key": k, **v}, ensure_ascii=False) + "\n"
                                                      for arm in valid for k, v in sorted(valid[arm].items()) if v["errors"]))

    if held and repaired:
        summary["delegation_skips"], summary["added_slots"] = {}, {}
        for arm in [x for x in arms if x != "A0"]:
            split = arm in REPAIRED
            wrong, total = [], 0
            for k in sorted(scope[arm]):
                spans = repaired[k]["spans"] if split else PT.unsplit_spans(repaired[k]["spans"])
                wrong += [f"{k} {s}" for s in PT.wrong_delegation(answers[arm].get(k), spans)]
                total += len(spans)
            summary["delegation_skips"][arm] = {"wrong": len(wrong), "slots": total, "where": wrong[:60]}
            if split:                      # unlabelled slots that only the split has: reported apart
                got = Counter(PT.outcome(answers[arm].get(k), s["slot"]) for k in sorted(scope[arm])
                              for s in repaired[k]["spans"] if s["added"])
                summary["added_slots"][arm] = {"slots": sum(got.values()), "given": dict(got.most_common())}

    for arm in [x for x in ALTS if x in answers]:
        readings_ = {k: PT.readings_of(answers[arm].get(k), repaired[k]) for k in sorted(scope[arm])}
        allc = [{"key": r["key"], "slot": r[f"{arm}_slot"], "ok": bool(r[f"{arm}_ok"]), "reading": r["reading"],
                 "allowed": r["allowed"]} for r in rows if f"{arm}_ok" in r]
        every = [c for c in allc if c["reading"] in PT.MAIN_READINGS]
        summary.setdefault("alts", {})[arm] = {"main": PT.alt_report(readings_, every), "all_labelled": PT.alt_report(readings_, allc)}
    if held and any(x in answers for x in ALTS):
        summary["certainty"] = certainty_report(a.run, {x: answers[x] for x in ALTS if x in answers}, repaired,
                                                valid, rows, out)
    for arm in [x for x in arms if x != "A0"]:       # measured answer size, for the token estimate of a full run
        sizes = [est_tokens(json.dumps(answers[arm][k], ensure_ascii=False)) for k in answers[arm]]
        summary.setdefault("output_tokens_per_article", {})[arm] = round(sum(sizes) / len(sizes)) if sizes else 0

    sheet = []
    for arm in [x for x in ("A3", "D3", "B2", "B4", "B5") if x in answers]:
        should = filled_should = other = filled_other = 0
        probs = []
        use = repaired if arm in REPAIRED else arts
        for k in sorted(scope[arm]):
            probs += [f"{k} {p}" for p in PT.effect_problems(answers[arm].get(k), use[k]["text"])]
            for s in use[k]["slots"]:
                eff = PT.effects_of(answers[arm].get(k), s["slot"])
                cue = use[k]["effect_slots"].get(s["slot"])
                if cue:
                    should += 1
                    filled_should += bool(eff)
                else:
                    other += 1
                    filled_other += bool(eff)
                if cue or eff:
                    sheet.append({"arm": arm, "key": k, "slot": s["slot"], "cues": " ".join(cue["cues"]) if cue else "",
                                  "clause": cue["clause"] if cue else s["tail"], "effect": json.dumps(eff, ensure_ascii=False)})
        summary["effect"][arm] = {"should_be_filled": should, "filled_of_those": filled_should,
                                  "other_slots": other, "filled_of_others": filled_other,
                                  "problems": len(probs), "first_problems": probs[:30]}
    if sheet:
        target = out / "effect_sheet.tsv"
        if target.exists():                              # hand judgements in an existing sheet are kept
            target = out / "effect_sheet.new.tsv"
        tsv(target, ["arm", "key", "slot", "cues", "clause", "effect", "value_ok", "unit_ok", "anchor_ok", "direction_ok", "note"], sheet)

    def line(name, v):
        return f"| {name} | {v['correct']}/{v['n']} | {v['share']:.1%} | {v['wilson95'][0]:.1%} to {v['wilson95'][1]:.1%} |"
    md = ["# Prompt trial: scores", "", "Labels are review candidates (single labeller or two-model consensus).", "",
          "## Kind asked by the reading table", "", "| side arm reading tier | correct | share | Wilson 95% |", "|---|---|---|---|",
          *[line(k, v) for k, v in summary["arms"].items()], "", "## Paired (McNemar, exact)", "",
          "| pair | n | only first | only second | p |", "|---|---|---|---|---|",
          *[f"| {k} | {v['n']} | {v['only_first']} | {v['only_second']} | {v['p_exact']} |" for k, v in summary["paired"].items()],
          "", "## Validator", "", *[f"- {k}: {v['passed']}/{v['n']} ({v['share']:.1%})" for k, v in summary["parse"].items()],
          "", "## Delegation skips on another predicate, and slots added by splitting", "",
          json.dumps({k: summary.get(k, {}) for k in ("delegation_skips", "added_slots")}, ensure_ascii=False, indent=1),
          "", "## Other readings (p is the model's ordering, not a calibrated probability unless the bands show it)", "",
          json.dumps({k: summary.get(k, {}) for k in ("alts", "output_tokens_per_article")}, ensure_ascii=False, indent=1),
          "", "## Certainty", "", json.dumps(summary.get("certainty", {}), ensure_ascii=False, indent=1),
          "", "## Effect slot", "", json.dumps(summary["effect"], ensure_ascii=False, indent=1), "",
          "## Problems", "", json.dumps(problems, ensure_ascii=False, indent=1), ""]
    write_json(out / "summary.json", summary)
    atomicio.write_text(out / "summary.md", "\n".join(md))
    print(out / "summary.md")


READ_N = 30                            # articles whose every slot is read by hand


def read_keys(run: Path, seed: str) -> list[str]:
    keys = [r["key"] for r in read_tsv(run / "sample" / "CONFIRM.tsv")]
    return sorted(keys, key=lambda k: PT.seeded(seed, "read", k))[:READ_N]


def certainty_report(run: Path, answers: dict, arts: dict, valid: dict, rows: list[dict], out: Path) -> dict:
    """Per slot of the first alts arm: the model's figures and the signals (score/signals.jsonl, score/refs.jsonl);
    agreement of the two runs; and, where score/read.tsv (key, slot, verdict right|gap|wrong) is filled in, how each
    of them separates right from wrong."""
    seed = json.loads((run / "sample" / "sample.json").read_text(encoding="utf-8"))["seed"]
    arm = next(iter(answers))
    other = next((x for x in answers if x != arm), None)
    sig, refs, problems, agree = [], [], Counter(), defaultdict(list)
    by_slot: dict[tuple, dict] = {}
    for key in sorted(answers[arm]):
        art, ans = arts[key], answers[arm][key]
        ids = CT.packet_ids(art["packet"])
        slots = {s["slot"] for s in art["slots"]}
        names = {v["name"] for v in art["lex"]} | {v.get("name") for v in ans.get("vocab") or [] if isinstance(v, dict)}
        reads = PT.readings_of(ans, art)
        got, errs = CT.check_refs(ans, art["open_refs"], ids)
        problems["refs"] += len(errs)
        refs += [dict(x, article=key) for x in got]
        mine = {n.get("slot"): n for n in ans.get("norms") or [] if isinstance(n, dict)}
        twin = {n.get("slot"): n for n in (answers[other].get(key) or {}).get("norms") or []
                if isinstance(n, dict)} if other else {}
        for sp, sl in zip(art["spans"], art["slots"]):
            n = mine.get(sp["slot"])
            if n is None:
                continue
            row = {"article": key, "slot": sp["slot"], "added": sp["added"], "p": reads.get(sp["slot"], {}).get("p"),
                   "alts": len(reads.get(sp["slot"], {}).get("alts", []))}
            choices, errs = CT.check_choices(n, ids, slots, names)
            problems["choices"] += len(errs)
            if not n.get("skip"):
                row["fit"], row["weak"], errs = CT.check_fit(n)
                problems["fit_weak"] += len(errs)
            row["choices"] = choices
            try:
                row.update(CT.signals(n, sp["clause"], art["text"], sl["hint"]))
            except Exception as e:  # noqa: BLE001 — a malformed norm has no formula signals
                row["signal_error"] = f"{type(e).__name__}: {str(e)[:80]}"
            v = valid[arm].get(key, {})
            row["parse_failed"], row["repair_needed"] = not v.get("ok"), bool(v.get("ok")) and not v.get("strict")
            if sp["slot"] in twin:
                same = CT.agreement(n, twin[sp["slot"]])
                for k, ok in same.items():
                    agree[k].append(ok)
                row["runs_differ"] = not all(same.values())
            sig.append(row)
            by_slot[key, sp["slot"]] = row
    atomicio.write_text(out / "signals.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sig))
    atomicio.write_text(out / "refs.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in refs))
    todo = out / "read.tsv"
    if not todo.exists():                                # a filled sheet is never overwritten
        tsv(todo, ["key", "slot", "verdict", "note"],
            [{"key": k, "slot": s["slot"]} for k in read_keys(run, seed) for s in arts[k]["slots"] if k in answers[arm]])
    report = {"arm": arm, "slots": len(sig), "with_choices": sum(bool(r["choices"]) for r in sig),
              "refs_chosen": len(refs), "form_problems": dict(problems),
              "agreement_of_two_runs": {k: {"same": sum(v), "n": len(v)} for k, v in agree.items()}}
    judged = [(by_slot.get((r["key"], r["slot"])), r["verdict"]) for r in read_tsv(todo) if r.get("verdict")]
    judged = [(x, v) for x, v in judged if x]
    if judged:
        report["read"] = {"slots": len(judged), "verdicts": dict(Counter(v for _, v in judged))}
        names = ("p", "fit", "alts", "uncovered_words", "ungrounded_terms", "numbers_missing", "kind_against_ending",
                 "parse_failed", "repair_needed", "formula_chars", "nesting", "quantifiers", "clause_chars", "runs_differ")
        sep = {}
        for name in names:
            right = [float(x[name]) for x, v in judged if v == "right" and x.get(name) is not None]
            wrong = [float(x[name]) for x, v in judged if v != "right" and x.get(name) is not None]
            sep[name] = CT.auc(right, wrong)
        report["read"]["auc_right_against_gap_or_wrong"] = sep
        bands = {}
        for name in ("p", "fit"):
            for lo, hi in PT.P_BANDS:
                sel = [v for x, v in judged if x.get(name) is not None and lo <= x[name] < hi]
                if sel:
                    bands[f"{name} {lo:.2f}-{min(hi, 1):.2f}"] = dict(Counter(sel))
        report["read"]["bands"] = bands
    return report


_TSV: dict = {}


def read_tsv_cached(path: Path) -> list[dict]:
    if path not in _TSV:
        _TSV[path] = read_tsv(path)
    return _TSV[path]


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["targets", "sample", "confirm", "repair", "packets", "score", "checksample", "sanctionsample", "check", "checkrepair",
                                     "checksheet"],
                    help="step of the trial, run in this order")
    ap.add_argument("--run", type=Path, required=True, help="run directory of the trial")
    ap.add_argument("--store", type=Path, help="targets: annot_merge run directory")
    ap.add_argument("--graph", type=Path, help="sample/confirm/repair: graph run directory (laws.jsonl, parsed/, edges)")
    ap.add_argument("--prior", type=Path, help="confirm: the trial run whose DEV and TEST laws are left out")
    ap.add_argument("--confirm", type=Path, help="checksample: the run whose CONFIRM laws are left out as well")
    ap.add_argument("--checked", type=Path, help="sanctionsample: the targeted-check run whose laws are left out as well")
    ap.add_argument("--plan", type=Path, help="checksample: plan.tsv of the batch run (the articles to draw from)")
    ap.add_argument("--seed", default="irt-1", help="sample: seed (default irt-1)")
    ap.add_argument("--dev-share", type=float, default=0.2, help="sample: share of laws kept for DEV")
    ap.add_argument("--max-chars", type=int, default=7000, help="sample: longest article packet taken")
    ap.add_argument("--max-slots", type=int, default=10, help="sample: most norm slots of an article taken")
    ap.add_argument("--packet-dir", type=Path, help="packets: where the request and answer files go (default DIR/arms); "
                    "the runner sees this path, so it should say nothing about the trial")
    ap.add_argument("--arms", help="packets/score: comma list of A1,A2,A3,D2,D3 (default all)")
    ap.add_argument("--leave-out", default="", help="score: comma list of packet numbers dropped in every arm (side result)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="targets: corpus parsing processes")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    a.arms = a.arms or ",".join(ARMS)
    if a.command == "targets" and not a.store:
        ap.error("targets needs --store")
    if a.command in ("sample", "confirm", "repair", "checksample", "sanctionsample") and not a.graph:
        ap.error(f"{a.command} needs --graph")
    if a.command == "confirm" and not a.prior:
        ap.error("confirm needs --prior")
    if a.command == "checksample" and not (a.prior and a.confirm and a.plan):
        ap.error("checksample needs --prior, --confirm and --plan")
    if a.command == "sanctionsample" and not (a.prior and a.confirm and a.checked and a.plan):
        ap.error("sanctionsample needs --prior, --confirm, --checked and --plan")
    with irscore_view.View("prompt trial: " + a.command, a.plain) as view:
        {"targets": cmd_targets, "sample": cmd_sample, "confirm": cmd_confirm, "repair": cmd_repair,
         "packets": cmd_packets, "score": cmd_score,
         "checksample": cmd_checksample, "sanctionsample": cmd_sanctionsample, "check": cmd_check, "checkrepair": cmd_checkrepair,
         "checksheet": cmd_checksheet}[a.command](a, view)
    return 0


if __name__ == "__main__":
    sys.exit(main())
