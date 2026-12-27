#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Trial of sym prompt versions on a labelled sample. No model is called: the packets are given to a runner.

  python scripts/ir_prompt_trial.py targets --run DIR --store MERGE_RUN     # labelled clauses of the stored answers
  python scripts/ir_prompt_trial.py sample  --run DIR --graph RUN [--seed S]  # DEV / TEST / EFFECT article lists
  python scripts/ir_prompt_trial.py packets --run DIR [--arms A1,A2,A3,D2,D3] # self-contained request files
  python scripts/ir_prompt_trial.py score   --run DIR [--arms ...]            # read the answer files and compare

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
from lawlean.llmops import prompt_trial as PT                      # noqa: E402
from lawlean.platform import atomicio                              # noqa: E402
from lawlean.quality import runio                                  # noqa: E402

PROMPTS = ROOT / "prompts"
ARMS = {"A1": ("task_sym.md", False, "TEST"), "A2": ("task_sym_v2.md", False, "TEST"),
        "A3": ("task_sym_v2.md", True, "EFFECT"), "D2": ("task_sym_v2.md", False, "DEV"),
        "D3": ("task_sym_v2.md", True, "DEV_EFFECT")}
TEST_QUOTA = {"no_power": 25, "no_right": 25, "power": 25, "prohibition": 25, "random": 20}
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
        sl, packet = PT.user_packet(st, law, key, art, sym.hints)
        if not sl or len(sl) > a.max_slots or len(packet) > a.max_chars:
            skipped["too_long"] += 1
            return None
        if law not in parsed:
            got, _ = irscore.read_articles(repo, {k for k in stored if k.startswith(law + ".")})
            parsed[law] = got
        inst = parsed[law].get(key, [])
        entries, usable = irscore.index_article(stored[key], inst)
        if not usable or [(e["slot"], e["uid"]) for e in entries] != [(s["slot"], s["unit"]) for s in sl]:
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
        return built[key]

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


def runio_sha(p: Path) -> str:
    from lawlean.platform import runs
    return runs.sha256_file(p)


def articles_of(run: Path) -> dict[str, dict]:
    return {r["key"]: r for r in map(json.loads, (run / "sample" / "articles.jsonl").open(encoding="utf-8"))}


def arm_packets(run: Path, seed: str, arm: str, size: int = 5) -> list[list[str]]:
    """The same division in every arm: effect articles first, so that A3 and D3 are the first packets of their side."""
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
   line, one line per article (five lines).
3. No other tool use: no search, no other file, no shell, no looking at other packets or answers.
4. Reply with one line saying the file is written.

Do not tell the runner anything about the purpose of the files.
"""


def cmd_packets(a, view) -> None:
    system = (PROMPTS / "system_base.md").read_text(encoding="utf-8")
    seed = json.loads((a.run / "sample" / "sample.json").read_text(encoding="utf-8"))["seed"]
    arts = articles_of(a.run)
    index_p = a.run / "arms" / "packets.json"
    index = json.loads(index_p.read_text(encoding="utf-8")) if index_p.is_file() else {}
    base = a.packet_dir or a.run / "arms"
    base.mkdir(parents=True, exist_ok=True)
    index_p.parent.mkdir(parents=True, exist_ok=True)
    atomicio.write_text(base / "HOW.md", HOW)
    for arm in a.arms.split(","):
        name, effect, _ = ARMS[arm]
        head, tail = PT.split_template((PROMPTS / name).read_text(encoding="utf-8"),
                                       (PROMPTS / "task_sym_effect.md").read_text(encoding="utf-8") if effect else "")
        d = base / arm
        (d / "answers").mkdir(parents=True, exist_ok=True)
        rows = []
        for i, keys in enumerate(arm_packets(a.run, seed, arm), 1):
            p, ans = d / f"packet_{i:02d}.md", d / "answers" / f"packet_{i:02d}.jsonl"
            text = PT.packet_text(system, head, tail, [arts[k] for k in keys], ans.resolve().as_posix())
            atomicio.write_text(p, text)
            rows.append({"packet": p.resolve().as_posix(), "answers": ans.resolve().as_posix(), "articles": keys,
                         "chars": len(text), "est_tokens": est_tokens(text), "sha256": runio_sha(p)})
        index[arm] = {"prompt": name, "effect_part": effect, "packets": rows}
        view.say(f"{arm}: {len(rows)} packets, ~{sum(r['est_tokens'] for r in rows):,} input tokens")
    write_json(index_p, index)


def arm_answers(run: Path, arm: str, index: dict) -> tuple[dict, list, list]:
    got, bad, missing = {}, [], []
    for p in index[arm]["packets"]:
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
    targets = [r for r in read_tsv(a.run / "inputs" / "targets.tsv") if r["key"] in arts]
    stored = {k: r["answer"] for k, r in accepted(a.run, set(arts)).items()}
    answers = {"A0": stored}
    scope = {"A0": set(arts)}
    valid: dict[str, dict] = {}
    problems = {}
    for arm in [x for x in a.arms.split(",") if x in index]:
        got, bad, missing = arm_answers(a.run, arm, index)
        keys = {k for p in index[arm]["packets"] for k in p["articles"] if Path(p["answers"]).is_file()}
        if not keys:
            continue
        answers[arm], scope[arm] = got, keys
        valid[arm] = {}
        for i, k in enumerate(sorted(keys), 1):
            valid[arm][k] = PT.validate(trial, got[k], arts[k]) if k in got else {"ok": False, "strict": False, "errors": ["no answer line"]}
            view.step(f"validate {arm}", i, len(keys))
        problems[arm] = {"bad_lines": bad, "missing_files": missing}
    out = a.run / "score"
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for t in targets:
        r = dict(t, side="DEV" if any(t["key"] == x["key"] for x in read_tsv_cached(a.run / "sample" / "DEV.tsv")) else "TEST")
        for arm in answers:
            if t["key"] in scope[arm]:
                got = PT.outcome(answers[arm].get(t["key"]), t["slot"])
                r[arm], r[f"{arm}_ok"] = got, int(PT.correct(got, t["reading"], t["allowed"]))
        rows.append(r)
    arms = list(answers)
    tsv(out / "clauses.tsv", ["side", *TARGET_COLS, *[c for x in arms for c in (x, f"{x}_ok")]], rows)

    summary: dict = {"arms": {}, "paired": {}, "parse": {}, "effect": {}, "problems": problems}
    groups = {"main": PT.MAIN_READINGS} | {r: (r,) for r in sorted({t["reading"] for t in targets})}
    for side in ("TEST", "DEV"):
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
        for first, second in (("A0", "A1"), ("A1", "A2"), ("A0", "A2"), ("A2", "A3"), ("A1", "A3"), ("A0", "D2"), ("D2", "D3")):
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

    sheet = []
    for arm in [x for x in ("A3", "D3") if x in answers]:
        should = filled_should = other = filled_other = 0
        probs = []
        for k in sorted(scope[arm]):
            probs += [f"{k} {p}" for p in PT.effect_problems(answers[arm].get(k), arts[k]["text"])]
            for s in arts[k]["slots"]:
                eff = PT.effects_of(answers[arm].get(k), s["slot"])
                cue = arts[k]["effect_slots"].get(s["slot"])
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
          "", "## Effect slot", "", json.dumps(summary["effect"], ensure_ascii=False, indent=1), "",
          "## Problems", "", json.dumps(problems, ensure_ascii=False, indent=1), ""]
    write_json(out / "summary.json", summary)
    atomicio.write_text(out / "summary.md", "\n".join(md))
    print(out / "summary.md")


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
    ap.add_argument("command", choices=["targets", "sample", "packets", "score"],
                    help="step of the trial, run in this order")
    ap.add_argument("--run", type=Path, required=True, help="run directory of the trial")
    ap.add_argument("--store", type=Path, help="targets: annot_merge run directory")
    ap.add_argument("--graph", type=Path, help="sample: graph run directory (laws.jsonl, parsed/, edges)")
    ap.add_argument("--seed", default="irt-1", help="sample: seed (default irt-1)")
    ap.add_argument("--dev-share", type=float, default=0.2, help="sample: share of laws kept for DEV")
    ap.add_argument("--max-chars", type=int, default=7000, help="sample: longest article packet taken")
    ap.add_argument("--max-slots", type=int, default=10, help="sample: most norm slots of an article taken")
    ap.add_argument("--packet-dir", type=Path, help="packets: where the request and answer files go (default DIR/arms); "
                    "the runner sees this path, so it should say nothing about the trial")
    ap.add_argument("--arms", help="packets/score: comma list of A1,A2,A3,D2,D3 (default all)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="targets: corpus parsing processes")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    a.arms = a.arms or ",".join(ARMS)
    if a.command == "targets" and not a.store:
        ap.error("targets needs --store")
    if a.command == "sample" and not a.graph:
        ap.error("sample needs --graph")
    with irscore_view.View("prompt trial: " + a.command, a.plain) as view:
        {"targets": cmd_targets, "sample": cmd_sample, "packets": cmd_packets, "score": cmd_score}[a.command](a, view)
    return 0


if __name__ == "__main__":
    sys.exit(main())
