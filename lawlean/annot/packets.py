# SPDX-License-Identifier: Apache-2.0
"""Blind labelling packets from the store: a random agreement sample, known-answer controls, a variant without script
hints, minimal pairs and adjudication packets. Nothing here calls a model.

A packet line carries an opaque `item` id and what the labeller reads. What each item is (sample, control, mutant, ...),
its record and, for controls, its known answer are in the key, a separate file that labellers never get.
"""
from __future__ import annotations

import hashlib
import math
import random
import re
from collections import Counter
from dataclasses import dataclass

from lawlean.annot import record, study

PACKET_FIELDS = ("law", "kind", "article", "modality", "sentence", "clause", "attached", "object", "subject", "condition",
                 "proviso", "group", "role", "negated", "joiner")
HINTS = ("group", "role", "modality")          # what the ablated variant leaves out
CONTROL_TIERS = ("consensus", "owner")
RANKED = "ranked"              # answer format of a key row: first to third choice with probabilities


@dataclass(frozen=True)
class Plan:
    per_class: int = 300
    packet_size: int = 100
    control_share: float = 0.05
    control_tiers: tuple = CONTROL_TIERS
    ablate: int = 300              # lines repeated without hints, spread over the codebooks
    mutants: int = 30              # minimal pairs per codebook
    seed: int = 20261225


# ── minimal pairs ───────────────────────────────────────────────────────────────────────────────

# (name, ending of the labelled words, its replacement). The first that matches the end of the span is used.
ENDING_SWAPS = (
    ("cannot>may", r"수 없([가-힣]{0,3})", r"수 있\1"),
    ("may>cannot", r"수 있([가-힣]{0,3})", r"수 없\1"),
    ("prohibition>may", r"(?:하여|해)서는\s*아니\s*된다", "할 수 있다"),
    ("obligation>may", r"(?:하여|해)야\s*한다", "할 수 있다"),
    ("presumption>deeming", r"것으로 추정한다", "것으로 본다"),
    ("deeming>presumption", r"것으로 본다", "것으로 추정한다"),
    ("negation>permission", r"지 아니한다", "지 아니할 수 있다"),
    ("statement>may", r"(?<!야 )(?<!야)한다", "할 수 있다"),
)
_ACTOR = r"(?<![가-힣])(?:[가-힣]+장관|시ㆍ도지사|[가-힣]*위원회)(?:은|는)(?![가-힣])"
_ANYONE = "누구든지"


def swap_ending(span: str) -> tuple[str, str] | None:
    """(name, new span) or None."""
    for name, pattern, repl in ENDING_SWAPS:
        m = re.search(f"(?:{pattern})$", span)
        if m:
            return name, span[:m.start()] + m.expand(repl)
    return None


def mutate(parts: tuple[str, str, str], fields: dict, field_name: str, kind: str) -> dict | None:
    """A minimal pair of one line: {swap, field, parts, fields}. `kind` is "ending" or "bearer"; `field_name` is the label
    field that an ending swap should change. A bearer swap changes `actor`. None when the line does not allow it."""
    prefix, span, suffix = parts
    out = dict(fields)
    clause = out.get("clause", "")
    if kind == "ending":
        got = swap_ending(span)
        if not got:
            return None
        name, new = got
        if clause:
            end = clause.rstrip(" .")
            c = swap_ending(end)
            if not c or c[0] != name:
                return None
            out["clause"] = c[1] + clause[len(end):]
        return {"swap": name, "field": field_name, "parts": (prefix, new, suffix), "fields": {**out, "sentence": prefix + new + suffix}}
    if _ANYONE in prefix:
        old, new = _ANYONE, "국토교통부장관은"
    else:
        found = list(re.finditer(_ACTOR, prefix))
        if not found:
            return None
        old, new = found[-1].group(0), _ANYONE
    i = prefix.rfind(old)
    prefix = prefix[:i] + new + prefix[i + len(old):]
    if old in clause:
        out["clause"] = clause.replace(old, new)
    out.pop("subject", None)
    return {"swap": f"bearer:{'anyone>authority' if old == _ANYONE else 'authority>anyone'}", "field": "actor",
            "parts": (prefix, span, suffix), "fields": {**out, "sentence": prefix + span + suffix}}


# ── items ───────────────────────────────────────────────────────────────────────────────────────

def item_id(seed: int, kind: str, record_id: str) -> str:
    return "i" + hashlib.sha256(f"{seed}:{kind}:{record_id}".encode("utf-8")).hexdigest()[:12]


def line_of(item: str, fields: dict, parts: tuple[str, str, str], ablated: bool = False) -> dict:
    out = {"item": item}
    out.update({k: fields[k] for k in PACKET_FIELDS if k in fields and not (ablated and k in HINTS)})
    out["marked"] = f"{parts[0]}⟦{parts[1]}⟧{parts[2]}"
    return out


def key_of(item: str, kind: str, line: study.Line, **more) -> dict:
    if kind != "adjudication":
        more["answer"] = RANKED
    return {"item": item, "kind": kind, "codebook": line.codebook, "record": line.rec["id"], "uid": line.uid,
            "packet": line.packet, "pid": line.pid, **more}


def chunks(rows: list, size: int) -> list[list]:
    """Balanced parts of at most about `size` rows."""
    if not rows:
        return []
    n = max(1, math.ceil(len(rows) / size))
    k = math.ceil(len(rows) / n)
    return [rows[i * k:(i + 1) * k] for i in range(n) if rows[i * k:(i + 1) * k]]


def build(lines: list[study.Line], marked, plan: Plan = Plan()) -> tuple[dict, list[dict], dict]:
    """(packet name -> lines, key rows, summary). `marked(record)` gives the sentence as (before, labelled words, after)
    or None when the text is not available; such lines are not sampled."""
    packets: dict[str, list[dict]] = {}
    keys: list[dict] = []
    summary: dict = {}
    books = [b for b in record.codebooks() if any(x.codebook == b and not x.copy and x.rec for x in lines)]
    per_ablate = math.ceil(plan.ablate / len(books)) if books and plan.ablate else 0
    ablate_left = plan.ablate
    for book in books:
        label_field = record.codebooks()[book]["label_field"]
        known = sorted((x for x in lines if x.codebook == book and not x.copy and x.rec), key=lambda x: x.key)
        pool = [x for x in known if x.tier == "silver"]             # settled lines serve as controls, not as sample
        parts = {}

        def parts_of(x):
            if x.key not in parts:
                parts[x.key] = marked(x.rec)
            return parts[x.key]

        rng = random.Random(f"{plan.seed}:sample:{book}")
        order = rng.sample(pool, len(pool))
        sample = []
        for x in order:
            if len(sample) == plan.per_class:
                break
            if parts_of(x):
                sample.append(x)
        taken = {x.key for x in sample}
        rows = []                                                       # (packet line, key row)
        for x in sample:
            i = item_id(plan.seed, "sample", x.rec["id"])
            rows.append((line_of(i, x.fields, parts_of(x)), key_of(i, "sample", x)))

        # minimal pairs: ending and bearer swaps in turn, on sampled lines
        mutants, want = [], {"ending": math.ceil(plan.mutants / 2), "bearer": plan.mutants // 2}
        if not book.startswith("hs5"):
            want = {"ending": plan.mutants, "bearer": 0}
        used = set()
        for kind, n in want.items():
            got = 0
            for x in sample:
                if got == n:
                    break
                if x.key in used:
                    continue
                m = mutate(parts_of(x), x.fields, label_field, kind)
                if m:
                    used.add(x.key)
                    got += 1
                    i = item_id(plan.seed, "mutant", x.rec["id"])
                    mutants.append((line_of(i, m["fields"], m["parts"]),
                                    key_of(i, "mutant", x, pair=item_id(plan.seed, "sample", x.rec["id"]), swap=m["swap"],
                                           field=m["field"])))
        rows += mutants
        rng.shuffle(rows)
        groups = chunks(rows, plan.packet_size)

        # known-answer controls: the stated share of each packet, never a sampled line
        controls = [x for x in known if x.tier in plan.control_tiers and x.key not in taken and parts_of(x)]
        controls = random.Random(f"{plan.seed}:control:{book}").sample(controls, len(controls))
        n_controls = 0
        for n, group in enumerate(groups, 1):
            want_c = max(1, round(len(group) * plan.control_share / (1 - plan.control_share))) if plan.control_share else 0
            for x in controls[:want_c]:
                i = item_id(plan.seed, "control", x.rec["id"])
                group.append((line_of(i, x.fields, parts_of(x)),
                              key_of(i, "control", x, expected=x.labels, expected_tier=x.tier)))
                n_controls += 1
            controls = controls[want_c:]
            random.Random(f"{plan.seed}:packet:{book}:{n}").shuffle(group)
            name = f"{book}_{n:02d}"
            packets[name] = [ln for ln, _ in group]
            keys += [{**k, "file": name, "variant": "hinted"} for _, k in group]

        take = min(per_ablate, ablate_left, len(sample))
        ablate_left -= take
        rows = []
        for x in random.Random(f"{plan.seed}:ablate:{book}").sample(sample, take):
            i = item_id(plan.seed, "ablation", x.rec["id"])
            rows.append((line_of(i, x.fields, parts_of(x), ablated=True),
                         key_of(i, "ablation", x, pair=item_id(plan.seed, "sample", x.rec["id"]))))
        for n, group in enumerate(chunks(rows, plan.packet_size), 1):
            name = f"abl_{book}_{n:02d}"
            packets[name] = [ln for ln, _ in group]
            keys += [{**k, "file": name, "variant": "ablated"} for _, k in group]
        summary[book] = {"pool": len(pool), "sample": len(sample), "mutants": len(mutants), "controls": n_controls,
                         "ablated": take, "packets": len(groups), **copies_of(lines, book, sample)}
    return packets, keys, summary


def copies_of(lines: list[study.Line], book: str, sample: list[study.Line]) -> dict:
    """How many sampled lines stand for further identical sentences (their first label was copied to them)."""
    n = Counter((x.rec["lineage"]["source"], x.rec["lineage"]["copied_from"])
                for x in lines if x.codebook == book and x.copy and x.rec)
    got = [n[(x.rec["lineage"]["source"], x.pid)] for x in sample]
    return {"sample_with_copies": sum(1 for c in got if c), "copy_records_of_sample": sum(got)}


# ── adjudication ────────────────────────────────────────────────────────────────────────────────

def reason_of(labels: dict) -> str:
    return labels.get("reason") or labels.get("note") or labels.get("cue") or ""


def store_disagreements(st: study.Study) -> list[dict]:
    """Lines whose two labellings in the store give different labels (independent lines only)."""
    first, second = {}, {}
    for r in st.records:
        ln = r["lineage"]
        if ln["copied_from"]:
            continue
        side = first if ln["source"] in study.FIRST_SOURCES else second if ln["source"] in study.SECOND_SOURCES else None
        if side is not None:
            side[(r["codebook"], r["uid"], ln["pid"])] = r
    out = []
    for key in sorted(second):
        a, b = first.get(key), second[key]
        if not a:
            continue
        name = record.codebooks()[a["codebook"]]["label_field"]
        if a["labels"].get(name) != b["labels"].get(name):
            out.append({"record": a["id"], "codebook": a["codebook"],
                        "first": {"labels": a["labels"], "model": a["lineage"]["labellers"][0]["model"]},
                        "second": {"labels": b["labels"], "model": b["lineage"]["labellers"][0]["model"]}})
    return out


def build_adjudication(lines: list[study.Line], disagreements: list[dict], marked, plan: Plan = Plan()) -> tuple[dict, list[dict], dict]:
    """Packets that show both labels and their reasons, in a seeded order and without naming the labellers, and ask for
    the label and the cue that decides it."""
    by_id = {x.rec["id"]: x for x in lines if x.rec}
    packets, keys, summary = {}, [], {}
    for book in record.codebooks():
        name = record.codebooks()[book]["label_field"]
        rows = []
        for d in sorted((d for d in disagreements if d["codebook"] == book), key=lambda d: d["record"]):
            x = by_id.get(d["record"])
            p = x and marked(x.rec)
            if not p:
                continue
            i = item_id(plan.seed, "adjudication", d["record"])
            readings = [{name: d[s]["labels"].get(name), "reason": reason_of(d[s]["labels"])} for s in ("first", "second")]
            random.Random(f"{plan.seed}:adjudicate:{i}").shuffle(readings)
            rows.append(({**line_of(i, x.fields, p), "readings": readings},
                         key_of(i, "adjudication", x, first=d["first"], second=d["second"])))
        random.Random(f"{plan.seed}:adjudicate:{book}").shuffle(rows)
        for n, group in enumerate(chunks(rows, plan.packet_size), 1):
            fname = f"adj_{book}_{n:02d}"
            packets[fname] = [ln for ln, _ in group]
            keys += [{**k, "file": fname, "variant": "hinted"} for _, k in group]
        if rows:
            summary[book] = {"adjudication": len(rows)}
    return packets, keys, summary


def guides(lines: list[study.Line]) -> dict:
    """codebook -> label field, allowed values and the guide files of the original labelling (a labeller needs them)."""
    out = {}
    for book, cb in record.codebooks().items():
        prompts = next((x.rec["lineage"]["prompts"] for x in lines if x.codebook == book and x.rec), None)
        if prompts is None:
            continue
        out[book] = {"label_field": cb["label_field"], "values": cb["values"], "fields": cb.get("fields", {}), "guides": prompts}
    return out


ANSWER_FORMAT = {
    "labels_file": "<packet>.labels.jsonl, one line per item, in the order of the packet",
    "label_line": "{item, candidates: [{label, p}, ...], <other codebook fields>, cue}",
    "candidates": "first, second, third choice: 1 to 3 different labels of the codebook, p in [0, 1], never rising, the "
                  "first above 0, sum at most 1 (the rest means some other label)",
    "adjudication_line": "{item, <label_field> (or \"split\"), cue}",
    "meta_file": "<packet>.meta.json: {model, prompt_sha256 of the packet guide}",
}
