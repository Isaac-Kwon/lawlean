# SPDX-License-Identifier: Apache-2.0
"""Merge the labels written for packets: agreement (same-model and cross-model apart), tiers, control drift, minimal
pairs and hint ablation. Original records are never changed; new records are added."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.annot import merge_ranked, record, stats

SPLIT = "split"                 # an adjudicator's "both readings stand"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def read_labels(directory: Path, model: str | None = None) -> tuple[list[dict], list[dict], list[Path]]:
    """(answers, problems, files read) of the `*.labels.jsonl` files of a directory. The model is read from
    `<packet>.meta.json`, or is `model` when there is none."""
    answers, problems, files = [], [], []
    for path in sorted(Path(directory).glob("*.labels.jsonl")):
        name = path.name[:-len(".labels.jsonl")]
        meta_path = path.with_name(f"{name}.meta.json")
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        files += [path] + ([meta_path] if meta_path.is_file() else [])
        who = str(meta.get("model") or model or "").split(" (")[0]
        if not who:
            problems.append({"file": name, "reason": "no model recorded: add a meta file or --model"})
            continue
        for n, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not text.strip():
                continue
            try:
                row = json.loads(text)
                item = row.pop("item")
            except (ValueError, KeyError, AttributeError):
                problems.append({"file": name, "line": n, "reason": "not a JSON object with an item id"})
                continue
            answers.append({"item": item, "model": who, "labels": row, "file": name, "line": n,
                            "path": path, "prompt_sha256": meta.get("prompt_sha256", "")})
    return answers, problems, files


def _field(book: str) -> str:
    return record.codebooks()[book]["label_field"]


def _check(key: dict, labels: dict) -> list[str]:
    if key["kind"] == "adjudication":
        v = labels.get(_field(key["codebook"]))
        ok = v == SPLIT or v in record.codebooks()[key["codebook"]]["values"]
        return [] if ok else [f"{_field(key['codebook'])}={v!r} is not in codebook {key['codebook']}"]
    return record.check_labels(key["codebook"], labels)


def parse_ranked(book: str, line: dict) -> tuple[dict, list, list[str]]:
    """(label line, candidates, problems) of a ranked answer. The label of the line is its first choice."""
    cb = record.codebooks()[book]
    allowed = {"candidates", "cue", *cb.get("fields", {})}
    bad = []
    if set(line) - allowed:
        bad.append("keys not in the answer format: " + ", ".join(sorted(set(line) - allowed)))
    if not isinstance(line.get("cue"), str) or not line["cue"].strip():
        bad.append("cue is missing or empty")
    cands = line.get("candidates")
    cands, _, wrong = record.read_candidates(book, cands)     # wrong figures alone: p is null, the line counts
    if wrong:
        return {}, [], bad + wrong
    labels = {cb["label_field"]: cands[0]["label"], **{k: v for k, v in line.items() if k != "candidates"}}
    return labels, cands, bad + record.check_labels(book, labels)


def _new_record(orig: dict, rid: str, source: str, labels: dict, labellers: list, tier: str, run: str, file: str,
                line: int, prompts: list, candidates: list | None = None) -> dict:
    name = _field(orig["codebook"])
    facets, unset = dict(orig["facets"]), dict(orig["unset"])
    facets["sense"] = labels.get(name)
    if "clause_function" in labels:
        facets["function"] = labels["clause_function"]
    if "actor" in labels and orig["codebook"].startswith("hs5"):
        facets["bearer"] = {"type": labels["actor"], "span": None}
    for f in ("sense", "function", "bearer"):
        if facets[f] is not None:
            unset.pop(f, None)
    out = {**orig, "id": rid, "tier": tier, "facets": facets, "unset": unset,
           "labels": {**labels, "pid": orig["lineage"]["pid"]}}
    out.pop("candidates", None)                 # probabilities belong to the labelling whose line is taken
    out.pop("p_invalid", None)
    if candidates:
        out["candidates"] = candidates
        if any(c["p"] is None for c in candidates):
            out["p_invalid"] = True
    out["lineage"] = {**orig["lineage"], "source": source, "source_run": run, "file": file, "line": line,
                      "labellers": labellers, "prompts": prompts}
    return out


def merge(records: list[dict], keys: list[dict], answers: list[dict], run_name: str = "merge", control_min: float = 0.9,
          file_of=lambda p: p.name) -> dict:
    """`keys` are the key rows of every packet run used, `answers` the rows of `read_labels`."""
    by_id = {r["id"]: r for r in records}
    by_item = {k["item"]: k for k in keys}
    rejected, got = [], {}                                     # (item, model) -> answer
    for a in answers:
        key = by_item.get(a["item"])
        if not key:
            rejected.append({"file": a["file"], "line": a["line"], "item": a["item"], "reason": "item is not in the key"})
            continue
        if key.get("answer") == "ranked":
            labels, cands, bad = parse_ranked(key["codebook"], a["labels"])
            a = {**a, "labels": labels, "candidates": cands}
        else:
            bad = _check(key, a["labels"])
        if bad or (a["item"], a["model"]) in got:
            rejected.append({"file": a["file"], "line": a["line"], "item": a["item"],
                             "reason": "; ".join(bad) or "item answered twice by one model"})
            continue
        got[(a["item"], a["model"])] = a
    answered = defaultdict(list)
    for (item, _), a in sorted(got.items()):
        answered[item].append(a)

    pairs = defaultdict(list)                   # (codebook, same|cross, hinted|ablated) -> [(first, new)]
    ablation = defaultdict(list)                # (codebook, model) -> [(hinted, ablated)] of one labeller
    controls = defaultdict(lambda: [0, 0])      # model -> [right, n]
    mutants = defaultdict(lambda: [0, 0])       # (model, swap) -> [changed, n]
    new, relabel = [], defaultdict(list)        # relabel: record id -> [answer]
    ranked = []                                 # sample answers with probabilities, against the first labelling
    for key in keys:
        orig = by_id.get(key["record"])
        if orig is None:
            continue
        name = _field(key["codebook"])
        for a in answered.get(key["item"], []):
            relation = "same_model" if a["model"] == orig["lineage"]["labellers"][0]["model"] else "cross_model"
            value = a["labels"].get(name)
            if key["kind"] in ("sample", "ablation"):
                pairs[(key["codebook"], relation, key["variant"])].append((orig["labels"][name], value))
                if key["kind"] == "sample":
                    relabel[orig["id"]].append(a)
                    if a.get("candidates"):
                        ranked.append({"codebook": key["codebook"], "model": a["model"], "candidates": a["candidates"],
                                       "other": orig["labels"][name]})
                else:
                    hinted = got.get((key["pair"], a["model"]))
                    if hinted:
                        ablation[(key["codebook"], a["model"])].append((hinted["labels"][name], value))
            elif key["kind"] == "control":
                controls[a["model"]][0] += value == key["expected"].get(name)
                controls[a["model"]][1] += 1
            elif key["kind"] == "mutant":
                base = got.get((key["pair"], a["model"]))
                if base:
                    mutants[(a["model"], key["swap"])][0] += base["labels"].get(key["field"]) != a["labels"].get(key["field"])
                    mutants[(a["model"], key["swap"])][1] += 1

    adjudicated = {k["record"]: answered[k["item"]][0] for k in keys if k["kind"] == "adjudication" and answered.get(k["item"])}
    tiers, disagreements = defaultdict(int), []
    for rid in sorted(relabel):
        orig = by_id[rid]
        name = _field(orig["codebook"])
        first_model = orig["lineage"]["labellers"][0]["model"]
        for a in relabel[rid]:
            prompts = [{"file": "labelling meta", "sha256": a["prompt_sha256"]}] if a["prompt_sha256"] else []
            new.append(_new_record(orig, f"relabel:{a['model']}:{a['item']}", "relabel", a["labels"],
                                   [{"model": a["model"], "role": "second"}], "silver", run_name, file_of(a["path"]),
                                   a["line"], prompts, a.get("candidates")))
        cross = [a for a in relabel[rid] if a["model"] != first_model]
        if not cross:
            tiers["silver"] += 1
            continue
        first = orig["labels"][name]
        others = sorted({a["labels"][name] for a in cross})
        labellers = [orig["lineage"]["labellers"][0]] + [{"model": a["model"], "role": "second"} for a in cross]
        verdict, labels, src = None, None, cross[0]
        cands = orig.get("candidates")
        if others == [first]:
            verdict, labels = "consensus", orig["labels"]
        else:
            adj = adjudicated.get(rid)
            if adj is None:
                disagreements.append({"record": rid, "codebook": orig["codebook"],
                                      "first": {"labels": orig["labels"], "model": first_model},
                                      "second": {"labels": cross[0]["labels"], "model": cross[0]["model"],
                                                 **({"candidates": cross[0]["candidates"]} if cross[0].get("candidates") else {})}})
                tiers["pending_adjudication"] += 1
                continue
            src = adj
            labellers.append({"model": adj["model"], "role": "adjudicator"})
            chosen = adj["labels"][name]
            if chosen == first:
                verdict, labels = "consensus", orig["labels"]
            elif chosen in others:
                verdict = "consensus"
                taken = next(a for a in cross if a["labels"][name] == chosen)
                labels, cands = taken["labels"], taken.get("candidates")
            else:
                verdict, labels = "contested", orig["labels"]
        tiers[verdict] += 1
        new.append(_new_record(orig, f"consensus:{rid}", "consensus", dict(labels), labellers, verdict, run_name,
                               file_of(src["path"]), src["line"], orig["lineage"]["prompts"], cands))

    copies = Counter((r["codebook"], r["lineage"]["source"], r["lineage"]["copied_from"])
                     for r in records if r["lineage"]["copied_from"])
    held = [copies[(by_id[r]["codebook"], by_id[r]["lineage"]["source"], by_id[r]["lineage"]["pid"])] for r in relabel]
    control_rows = {m: {"n": n, "right": right, "accuracy": right / n, "alarm": right / n < control_min}
                    for m, (right, n) in sorted(controls.items())}
    missing = [k["item"] for k in keys if not answered.get(k["item"])]
    return {
        "records": records + new,
        "summary": {
            "schema": "lawlean.annot-merge/v1", "items": len(keys), "answered": len(keys) - len(missing),
            "missing": len(missing), "rejected": len(rejected), "new_records": len(new), "tiers": dict(sorted(tiers.items())),
            "agreement": {f"{b} {r} {v}": stats.kappa(p) for (b, r, v), p in sorted(pairs.items())},
            "ablation_vs_hinted": {f"{b} {m}": stats.kappa(p) for (b, m), p in sorted(ablation.items())},
            "controls": control_rows, "control_threshold": control_min,
            "control_alarm": any(c["alarm"] for c in control_rows.values()),
            "minimal_pairs": {f"{m} {s}": {"n": n, "changed": c} for (m, s), (c, n) in sorted(mutants.items())},
            "copies": {"relabelled_lines": len(relabel), "with_copies": sum(1 for c in held if c), "copy_records": sum(held)},
            "ranked": merge_ranked.report(ranked),
        },
        "disagreements": disagreements, "rejected": rejected, "missing": missing,
    }


def markdown(s: dict) -> str:
    out = ["# Merged labelling", "",
           f"Items {s['items']}; answered {s['answered']}; missing {s['missing']}; rejected answers {s['rejected']}; "
           f"new records {s['new_records']}.", "",
           "Tiers of the relabelled sample lines: " + (", ".join(f"{k} {v}" for k, v in s["tiers"].items()) or "none") + ".",
           "Same-model agreement is consistency of one labeller, not accuracy. `consensus` needs two different models.", ""]
    for title, table in (("Agreement with the first labelling", s["agreement"]),
                         ("Without hints against the same labeller with hints", s["ablation_vs_hinted"])):
        out += [f"## {title}", "", "| codebook, relation | n | agree | kappa |", "|---|---:|---:|---:|"]
        out += [f"| {k} | {v['n']} | {v['observed']:.3f} | {'' if v['kappa'] is None else format(v['kappa'], '.3f')} |"
                for k, v in table.items() if v["n"]]
        out.append("")
    out += ["## Known-answer controls", ""]
    if not s["controls"]:
        out.append("No controls were answered (the store has no consensus or owner labels to draw them from, or none were packed).")
    for m, c in s["controls"].items():
        out.append(f"- {m}: {c['right']}/{c['n']}" + (f"  **DRIFT ALARM** (below {s['control_threshold']})" if c["alarm"] else ""))
    out += ["", "## Minimal pairs (the label must change)", ""]
    out += [f"- {k}: changed {v['changed']}/{v['n']}" for k, v in s["minimal_pairs"].items()] or ["- none answered"]
    c = s["copies"]
    out += ["", "## Lines with copied labels", "",
            f"Of {c['relabelled_lines']} relabelled lines, {c['with_copies']} stand for further identical sentences "
            f"({c['copy_records']} copy records). The new label and tier go to the representative line only; its copies keep "
            "the first label and stay as they were.", ""]
    out += merge_ranked.markdown(s["ranked"])
    return "\n".join(out) + "\n"
