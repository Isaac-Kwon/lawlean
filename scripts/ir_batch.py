#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The sym rerun of the law articles (kinds and effects in one prompt) by Anthropic Message Batches.

  python scripts/ir_batch.py init    --run-dir D --graph RUN --plan PLAN.tsv --tranche1 RERUN.tsv
  python scripts/ir_batch.py measure --run-dir D            # build every request: sizes, price tier (no network)
  python scripts/ir_batch.py run     --run-dir D [--tranche 1|2] [--max-usd X] [--owner-approved-submit]
  python scripts/ir_batch.py resolve --run-dir D --part part-0003 (--batch-id ID | --not-sent)
  python scripts/ir_batch.py report  --run-dir D
  python scripts/ir_batch.py compare --run-dir D --stored ACCEPTED.jsonl.gz

PLAN.tsv is the plan.tsv of the stored sym run (article, law, group); RERUN.tsv has a column `article` (tranche 1).
A configuration with `review_tranche` (configs/ir_batch_review.json) also needs --owner-approved-review at init and
run, takes only its fixed article list, and marks every answer as an unread review candidate. A configuration with
`recheck_of` asks about the accepted answers of that run directory (a sibling of --run-dir): lawlean/llmops/second_ask.py.
Without --owner-approved-submit, `run` only writes the next request file: no key is read and nothing
is sent. With it the key is read by the anthropic SDK from where the other batch code reads it; it is never printed
or stored. Ctrl-C leaves a submitted batch on the server; the same command collects it without paying again.
The run directory is described in lawlean/llmops/irbatch.py. Exit codes: 3 cost cap, 4 unresolved submission.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import irscore              # noqa: E402
from lawlean.llmops import certainty as CT      # noqa: E402
from lawlean.llmops import penalty_read
from lawlean.llmops import irbatch as IB        # noqa: E402
from lawlean.llmops import carried               # noqa: E402
from lawlean.llmops import phrases as PH          # noqa: E402
from lawlean.llmops import irsheet as SH         # noqa: E402
from lawlean.llmops import second_ask           # noqa: E402
from lawlean.llmops import ranges              # noqa: E402
from lawlean.llmops import prompt_trial as PT   # noqa: E402
from lawlean.llmops import runs                 # noqa: E402
from lawlean.platform import progress           # noqa: E402

STAGE = "ir-batch"
CONFIG = ROOT / "configs" / "ir_batch.json"
PROMPTS = ROOT / "prompts"


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _walk(n):
    yield n.get("text") or ""
    for c in n.get("children") or []:
        yield from _walk(c)


class Builder:
    """Article -> request parts, built as the packets of the held-out test were (repaired slots, base terms only)."""

    def __init__(self, graph: Path, articles: dict[str, tuple[str, int]], alts: bool, marks: bool = False,
                 penalties: bool = False, provisos: int = 0, phrases: bool = False) -> None:
        from lawlean.llm.store import Store
        self.sym = load("sym_run", "13_sym_run.py")
        self.store = Store(graph)
        self.store.filter = {law for law, _ in articles.values()}
        self.base = self.sym.load_base_vocab()
        self.articles, self.alts, self.marks = articles, alts, marks
        self.penalties = penalties                   # sym/p6: the penalties code reads, shown and compared
        self.provisos = provisos                     # sym/p7: penalty provisos get slots, linked to their base
        self.phrases = phrases                       # sym/p11: the numbered phrases of the text, listed after the article
        self.cache: dict[str, dict] = {}

    def one(self, key: str) -> dict | None:
        law = self.articles[key][0]
        if law not in self.cache:
            self.cache[law] = dict(self.store.articles(law)) if law in self.store.laws else {}
        art = self.cache[law].get(key)
        if art is None:
            return None
        slots, packet = PT.user_packet(self.store, law, key, art, self.sym.hints, True, self.provisos)
        if not slots:
            return None
        notes = {}
        found = ranges.find(self.store, key, "\n".join(_walk(art))) if self.provisos >= 2 else []      # sym/p9
        if found:
            packet += "\n" + ranges.block(found)
        if self.marks:                               # sym/p5: effect marks and the lead of cut slots
            hints = {s["slot"]: s["hint"] for s in slots}
            link = {s["slot"]: s["except_of"] for s in slots if s.get("except_of")}
            spans = [dict(s, hint=hints[s["slot"]], **({"except_of": link[s["slot"]]} if s["slot"] in link else {}))
                     for s in irscore.slot_spans(law, art, True, self.provisos)]
            notes = PT.slot_notes(spans)
            if self.penalties:
                notes["penalties"] = penalty_read.slot_readings(law, art, spans)
            if self.provisos >= 2:
                items = {}
                for s in slots:
                    lead = self.store_lead(law, art, s["unit"])
                    if s.get("item") and lead:
                        items[s["slot"]] = lead
                notes.update(PT.p9_notes(spans, items))
            packet = PT.annotate(packet, notes)
        if self.alts:
            refs = CT.open_refs(self.store.edges_from(key))
            packet += "\n" + CT.open_refs_block(refs) if refs else ""
        lex = self.sym.lexicon_for([], self.base, art.get("text", "") + json.dumps(art.get("children", []), ensure_ascii=False))
        lexicon = self.sym.trial.lexicon_text([])
        if lex:
            lines = self.sym.trial.lexicon_text(lex).split("\n")[len(PT.CORE_ROLES):]
            lexicon += "\n### 이 조문에 나오는 기본 어휘 (이미 선언됨)\n" + "\n".join(lines)
        if self.phrases:
            found_phrases = PH.cut(self.store.base(law), art, slots)
            packet += "\n" + PH.block(found_phrases)
            notes["phrases"] = found_phrases
        return {"law": law, "slots": slots, "packet": packet, "lexicon": lexicon, "lex": lex, "text": "\n".join(_walk(art)),
                **({"ranges": found} if found else {}), **notes}

    @staticmethod
    def store_lead(law: str, art: dict, unit: str) -> str:
        """The text of the unit that holds the item `unit`."""
        texts = dict(irscore._nodes(law, art))
        return texts.get(unit.rsplit(".", 1)[0], "")

    def __call__(self, keys: list[str]) -> dict:
        return {k: self.one(k) for k in keys}


class Client:
    """The existing Anthropic batch client; a batch is created without SDK retries, so it cannot be made twice."""

    def __init__(self, model: str) -> None:
        from lawlean.llm.claude import Claude
        self.reads = Claude(model)
        self.sends = Claude(model)
        self.sends.client = self.sends.client.with_options(max_retries=0)

    def submit(self, requests):
        return self.sends.submit(requests)

    def status(self, batch_id):
        return self.reads.status(batch_id)

    def download(self, batch_id, path):
        return self.reads.download(batch_id, path)


@contextlib.contextmanager
def locked(rd: Path):
    """One command at a time on a run directory (a job of the daemon and a shell would pay twice)."""
    fh = (rd / ".lock").open("a+")
    try:
        try:
            if sys.platform == "win32":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise IB.Stop(f"{rd} is in use by another command") from None
        yield
    finally:
        fh.close()


def file_ref(p: Path) -> dict:
    return {"file": str(p), "sha256": runs.sha256(p)}


def manifest(run: IB.Run, params: dict, status: str) -> None:
    rd = run.rd
    outputs = [p for p in [rd / n for n in ("config.json", "system.txt", "articles.tsv", "state.json", "report.md",
                                            "report.json", "measure.json", "compare.json", "compare_sample.tsv")]
               if p.is_file()] + sorted(p for d in ("requests", "results", "answers") for p in (rd / d).glob("*")
                                        if p.is_file())
    cfg = {k: run.cfg[k] for k in ("model", "max_tokens", "alts", "prompt_sha256", "system_sha256", "prices_usd_per_mtok")}
    cfg.update({k: run.cfg.get(k) for k in ("prompt_version", "code_commit")})
    cfg["thinking"] = cfg["effort"] = "model default (not sent)"
    runs.write_manifest(rd, STAGE, params=dict(params, config=cfg, usage_by_part=run.usage_by_part()), inputs=run.cfg["inputs"], outputs=outputs,
                        status=status, model=run.cfg["model"])


def cmd_init(a) -> None:
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    cfg["alts"] = cfg["alts"] or a.alts
    review = cfg.get("review_tranche")
    if review and not a.owner_approved_review:
        raise IB.Stop(f"review tranche {review}: needs --owner-approved-review (only on the owner's word)")
    if not review:
        IB.require_version(cfg, ROOT)
    with a.plan.open(encoding="utf-8") as fh:
        plan = [ln.rstrip("\n").split("\t") for ln in fh][1:]
    with a.tranche1.open(encoding="utf-8", newline="") as fh:
        first = {r["article"] for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)}
    lost = first - {r[0] for r in plan}
    if lost:
        raise IB.Stop(f"{len(lost)} articles of tranche 1 are not in the plan, e.g. {sorted(lost)[:3]}")
    if review:                                       # the fixed list only; there is no rest to send
        plan = [r for r in plan if r[0] in first]
        with a.tranche1.open(encoding="utf-8", newline="") as fh:       # the frozen hash of each first request
            cfg["body_sha256"] = {r["article"]: r.get("request_sha256") or ""
                                  for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)}
        IB.require_version(cfg, ROOT, [r[0] for r in plan])
    rows = sorted(((r[0], r[1], 1 if r[0] in first else 2) for r in plan), key=lambda r: r[2])
    a.run_dir.mkdir(parents=True, exist_ok=True)
    inputs = [file_ref(a.plan), file_ref(a.tranche1)] + [file_ref(a.graph / f) for f in
                                                         ("laws.jsonl", "edges.jsonl", "terms.jsonl", "term_uses.jsonl")
                                                         if (a.graph / f).is_file()]
    cfg["graph"] = str(a.graph.resolve())
    IB.init(a.run_dir, cfg, PROMPTS, rows, inputs)
    manifest(IB.Run(a.run_dir, PROMPTS), {"command": "init"}, "planned")
    print(f"{len(rows):,} articles, tranche 1: {len(first):,} → {a.run_dir}")


class RecheckBuilder:
    """The requests of a recheck run: the first request of the other run plus its accepted answer. The first request has
    to be the frozen one; an article without an accepted first answer is not asked."""

    def __init__(self, run: IB.Run) -> None:
        first = run.rd.parent / run.cfg["recheck_of"]
        if not (first / "config.json").is_file():
            raise IB.Stop(f"{first}: the first run is not there")
        self.first = IB.Run(first, PROMPTS)
        self.version = run.cfg.get("prompt_version")
        self.instructions = (PROMPTS / run.cfg["recheck_prompt"]).read_text(encoding="utf-8")
        if hashlib.sha256((PROMPTS / run.cfg["recheck_prompt"]).read_bytes()).hexdigest() \
                != run.cfg["prompt_sha256"][run.cfg["recheck_prompt"]]:
            raise IB.Stop("the recheck prompt differs from the one this run was initialised with")
        self.reqs, self.progress = SH.first_requests(first), self.first.progress()
        self.frozen = run.cfg.get("body_sha256") or {}
        open_ = [k for k in run.articles if not self.progress.get(k, {}).get("final")]
        if open_:
            raise IB.Stop(f"the first run is not finished for {len(open_)} articles, e.g. {open_[:3]}")
        self.stage = run.cfg.get("stage") or "recheck"
        self.after: dict[str, dict] = {}             # sym/p11: the answers of the targeted second request
        if run.cfg.get("after"):
            between = run.rd.parent / run.cfg["after"]
            if not (between / "config.json").is_file():
                raise IB.Stop(f"{between}: the run in between is not there")
            mid = IB.Run(between, PROMPTS)
            done = mid.progress()
            open_ = [k for k in mid.articles if not done.get(k, {}).get("final")]
            if open_:
                raise IB.Stop(f"{between.name} is not finished for {len(open_)} articles, e.g. {open_[:3]}")
            self.after = {k: s["rows"][-1]["answer"] for k, s in done.items()
                          if s["rows"] and s["rows"][-1]["status"] == "accepted"}
        self.sym = builder_of(self.first).sym              # the validator of the first run

    def one(self, key: str) -> dict | None:
        rows = self.progress[key]["rows"]
        if not rows or rows[-1]["status"] != "accepted":
            return None
        req = self.reqs[key]
        if self.frozen and IB.body_sha256(self.first.params(req)) != self.frozen.get(key):
            raise IB.Stop(f"{key}: the first request is not the frozen one; nothing sent")
        first = self.after.get(key) or rows[-1]["answer"]
        if self.version not in IB.P11_VERSIONS:
            look = carried.places(first, req) if self.version in IB.P10_VERSIONS else []
            user = second_ask.user_message(req["user"], self.instructions, first, look)
        elif self.stage == "reask":
            user = PH.reask_message(req["user"], self.instructions, first, req)
            if user is None:                         # every phrase answered and its place found: nothing to ask
                return None
        else:
            user = PH.recheck_message(req["user"], self.instructions, first, req)
        return {"law": req["law"], "slots": req["slots"], "lex": req["lex"], "text": req["text"],
                "user": user, "first": first, **{k: req[k] for k in IB.BUILT_KEYS if k in req}}

    def __call__(self, keys: list[str]) -> dict:
        return {k: self.one(k) for k in keys}


def builder_of(run: IB.Run) -> Builder | RecheckBuilder:
    if run.cfg.get("recheck_of"):
        return RecheckBuilder(run)
    return Builder(Path(run.cfg["graph"]), run.articles, run.cfg["alts"], run.cfg.get("effect_marks", False),
                   run.cfg.get("penalty_read", False), IB.slots_mod.proviso_level(run.cfg.get("prompt_version")),
                   run.cfg.get("prompt_version") in IB.P11_VERSIONS)


def cmd_run(a) -> None:
    run = IB.Run(a.run_dir, PROMPTS)
    if run.cfg.get("review_tranche") and not a.owner_approved_review:
        raise IB.Stop(f"review tranche {run.cfg['review_tranche']}: needs --owner-approved-review (only on the owner's word)")
    IB.require_version(run.cfg, ROOT, run.articles)
    build = builder_of(run)
    trial = build.sym.trial
    client = Client(run.cfg["model"]) if a.owner_approved_submit else None
    total = sum(t == a.tranche for _, t in run.articles.values())

    def counts(r: IB.Run) -> None:
        done = sum(1 for k, s in r.progress().items() if s["final"] and r.articles[k][1] == a.tranche)
        progress.update(done=done)

    progress.phase(f"tranche {a.tranche}", total=total, unit="article")
    status = "running"
    params = {"command": "run", "tranche": a.tranche, "max_usd": a.max_usd, "submit": a.owner_approved_submit}
    try:
        got = run.drive(a.tranche, build, trial, a.max_usd, client=client, approved=a.owner_approved_submit,
                        poll=a.poll, say=lambda m: print(m, flush=True), collected=counts)
        status = "ok" if got == "done" else "planned"
    except IB.Stop as e:
        status = "stopped"
        raise e
    except KeyboardInterrupt:
        status = "interrupted"
        print("interrupted: a submitted batch stays on the server; the same command collects it", file=sys.stderr)
        raise SystemExit(130) from None
    finally:
        manifest(run, params, status)


def cmd_measure(a) -> None:
    """Every request is built and sized; nothing is sent."""
    run = IB.Run(a.run_dir, PROMPTS)
    build = builder_of(run)
    fixed = IB.est_tokens(run.system)
    sizes, slots, empty, over = [], [], [], []
    by: dict[int, Counter] = {}
    other = []                                   # review tranche: requests that differ from the frozen ones
    progress.phase("measure", total=len(run.articles), unit="article")
    for i, (key, (_, tranche)) in enumerate(run.articles.items(), 1):
        b = build.one(key)
        if i % 500 == 0:
            progress.update(done=i)
            print(f"{i:,}/{len(run.articles):,}", file=sys.stderr, flush=True)
        if b is None:
            empty.append(key)
            continue
        req = run.request(key, b, "")
        if run.cfg.get("review_tranche") and not run.cfg.get("recheck_of") \
                and IB.body_sha256(run.params(req)) != run.cfg["body_sha256"].get(key):
            other.append(key)
        sizes.append(req["est_in"])
        slots.append(len(req["slots"]))
        by.setdefault(tranche, Counter()).update({"articles": 1, "slots": len(req["slots"]), "est_in": req["est_in"]})
        if req["est_in"] > run.cfg["price_tier_tokens"]:
            over.append([key, req["est_in"], len(req["slots"])])

    def q(x):
        x = sorted(x)
        return {str(p): x[min(len(x) - 1, int(len(x) * p))] for p in (0.5, 0.9, 0.99, 0.999)} | {"max": x[-1]} if x else {}
    out = {"system_est_tokens": fixed, "articles": len(sizes), "without_slots": len(empty), "est_in": q(sizes),
           "slots": q(slots), "over_price_tier": over, "by_tranche": {str(k): dict(v) for k, v in sorted(by.items())}}
    IB.write_atomic(a.run_dir / "measure.json", json.dumps(out, ensure_ascii=False, indent=1))
    manifest(run, {"command": "measure"}, "planned")
    print(json.dumps({**out, "over_price_tier": len(over)}, ensure_ascii=False, indent=1))
    if run.cfg.get("review_tranche"):
        if other or empty:
            raise IB.Stop(f"{len(other)} requests differ from the frozen ones and {len(empty)} articles have no slots "
                          f"here, e.g. {(other + empty)[:3]}; do not send")
        print(f"all {len(sizes):,} requests are the frozen ones")


def cmd_resolve(a) -> None:
    run = IB.Run(a.run_dir, PROMPTS)
    run.resolve(a.part, None if a.not_sent else a.batch_id)
    manifest(run, {"command": "resolve", "part": a.part, "sent": not a.not_sent}, "running")


def cmd_report(a) -> None:
    run = IB.Run(a.run_dir, PROMPTS)
    run.write_report()
    print((a.run_dir / "report.md").read_text(encoding="utf-8"))


def cmd_compare(a) -> None:
    run = IB.Run(a.run_dir, PROMPTS)
    keys = set(IB.final_rows(run))
    stored = {}
    op = gzip.open if a.stored.suffix == ".gz" else open
    with op(a.stored, "rt", encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            if r["key"] in keys and r.get("ok", True):
                stored[r["key"]] = r["answer"]
    report, sample = IB.compare(run, stored)
    IB.write_atomic(a.run_dir / "compare.json", json.dumps(report, ensure_ascii=False, indent=1))
    IB.write_atomic(a.run_dir / "compare_sample.tsv", "key\tslot\told\tnew\tclause\n" + "".join(
        f"{r['key']}\t{r['slot']}\t{r['old']}\t{r['new']}\t{clause}\n" for r, clause in with_clauses(run, sample)))
    manifest(run, {"command": "compare", "stored": runs.sha256(a.stored)}, "ok")
    print(json.dumps(report, ensure_ascii=False, indent=1))


def with_clauses(run: IB.Run, sample: list[dict]):
    """The sampled slots with the tail of their clause, taken from the request that was sent."""
    want = {r["key"] for r in sample}
    tails = {}
    for p in sorted((run.rd / "requests").glob("*.jsonl.gz")):
        for r in IB.read_lines(p):
            if r["key"] in want:
                tails.update({(r["key"], s["slot"]): str(s.get("tail", "")).replace("\t", " ").replace("\n", " ")
                              for s in r["slots"]})
    return [(r, tails.get((r["key"], r["slot"]), "")) for r in sample]


def main(argv: list[str] | None = None) -> None:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--run-dir", type=Path, required=True, help="the run directory, the same for both tranches")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", parents=[common])
    p.add_argument("--graph", type=Path, required=True, help="graph run (laws.jsonl, parsed/, edges.jsonl)")
    p.add_argument("--plan", type=Path, required=True, help="plan.tsv of the stored sym run")
    p.add_argument("--tranche1", type=Path, required=True, help="TSV with a column article")
    p.add_argument("--config", type=Path, default=CONFIG)
    p.add_argument("--alts", action="store_true", help="add the other-readings part to the prompt")
    p.add_argument("--owner-approved-review", action="store_true",
                   help="set up a review tranche of a version that has not passed its check (only on the owner's word)")
    p.set_defaults(fn=cmd_init)
    sub.add_parser("measure", parents=[common]).set_defaults(fn=cmd_measure)
    p = sub.add_parser("run", parents=[common])
    p.add_argument("--tranche", type=int, choices=[1, 2], default=1, help="1: the listed articles; 2: the rest")
    p.add_argument("--max-usd", type=float, help="optional cap in dollars over the whole run directory (no default)")
    p.add_argument("--owner-approved-submit", action="store_true", help="send batches (only on the owner's word)")
    p.add_argument("--owner-approved-review", action="store_true",
                   help="run a review tranche; its answers are marked unread review candidates (only on the owner's word)")
    p.add_argument("--poll", type=float, default=60.0, help="seconds between status checks")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("resolve", parents=[common])
    p.add_argument("--part", required=True, help="the interrupted part, e.g. part-0003")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--batch-id", help="the batch exists: its ID")
    g.add_argument("--not-sent", action="store_true", help="no batch was made: send the part again")
    p.set_defaults(fn=cmd_resolve)
    sub.add_parser("report", parents=[common]).set_defaults(fn=cmd_report)
    p = sub.add_parser("compare", parents=[common])
    p.add_argument("--stored", type=Path, required=True, help="accepted answers of the stored run (JSONL, .gz)")
    p.set_defaults(fn=cmd_compare)
    a = ap.parse_args(argv)
    try:
        if a.cmd != "init":
            if not a.run_dir.is_dir():
                raise IB.Stop(f"{a.run_dir}: no such run directory")
        a.run_dir.mkdir(parents=True, exist_ok=True)
        with locked(a.run_dir):
            a.fn(a)
    except IB.Stop as e:
        print(str(e), file=sys.stderr)
        raise SystemExit(e.code) from None


if __name__ == "__main__":
    main()
