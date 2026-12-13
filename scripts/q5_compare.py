# SPDX-License-Identifier: Apache-2.0
"""Q5 items 1-3: compare rule-based / morphological readings of each norm slot with the accepted sym run.

  python scripts/q5_compare.py --sym <run>/sym_run/haiku_laws --out <pipeline out the run was built from>

Writes a run directory with rows.jsonl (one row per slot of an accepted article), stats.json, confusion.tsv
and samples.md (random samples of every candidate class, for hand checking).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.corpus import slots                                   # noqa: E402
from lawlean.corpus.ids import make_uid                            # noqa: E402
from lawlean.nlp.clauses import analyze_sentence                   # noqa: E402
from lawlean.quality import q5nlp, runio                           # noqa: E402

CORE = {"행위자", "상대방", "대상", "내용"}
ATOM = re.compile(r"([가-힣A-Za-z_][가-힣A-Za-z0-9_ㆍ·]*)\(")
SEED = 20261212


def names(formula: str) -> list[str]:
    return [n for n in ATOM.findall(formula or "") if n not in CORE]


def trivial(f: str) -> bool:
    return (f or "").strip() in ("", "⊤", "true", "True")


def walk(node, parts):
    p = parts + [(node["kind"], node["num"], node["branch"])]
    yield node, p
    for c in node.get("children") or []:
        yield from walk(c, p)


def locate(slot: dict, text: str) -> tuple[str, str] | None:
    """(sentence, clause) of a slot inside its unit text."""
    for s in slots.sentences(text):
        for c in ([s] if slots._PURPOSE.search(s) else slots.clauses(s)):
            if c[-30:] == slot["tail"]:
                return s, c
    return None


def subject_candidate(sentence: str, clause: str) -> dict | None:
    """The actor the surface text names for this clause: the last 은/는 phrase that starts before the clause
    ends, else the last 이/가 phrase outside condition clauses."""
    end = sentence.find(clause) + len(clause)
    found = []
    for cl in analyze_sentence(sentence):
        if cl["start"] >= end:
            continue
        found += [c for c in cl["candidates"] if c["role"] == "subject"
                  and (cl["kind"] != "condition" or c["particle"] in ("은", "는"))]
    topic = [c for c in found if c["particle"] in ("은", "는")]
    pick = topic or found
    return pick[-1] if pick else None


def role_candidates(sentence: str, role: str) -> list[dict]:
    return [c for cl in analyze_sentence(sentence) for c in cl["candidates"] if c["role"] == role]


def do_law(job):
    lawid, keys, items, skips, out = job
    parsed = json.loads((out / "parsed" / f"{lawid}.json").read_text(encoding="utf-8"))
    vocab_gloss = {v["name"]: " ".join(str(v.get(k) or "") for k in ("gloss", "phrase", "def")) for v in items["vocab"]}
    rows = []
    for art in parsed["articles"]:
        uid = make_uid(lawid, [(art["kind"], art["num"], art["branch"])])
        if uid not in keys:
            continue
        units = {make_uid(lawid, p): n for n, p in walk(art, [])}
        art_text = " ".join((n.get("text") or "") for n in units.values())
        by_slot = {it["slot"]: it for it in items["norms"].get(uid, [])}
        by_unit = defaultdict(list)
        for kind in ("sanctions", "deemings"):
            for it in items[kind].get(uid, []):
                by_unit[it.get("src")].append(kind[:-1])
        prior = ""
        for sl in slots.article_slots(lawid, art):
            node = units.get(sl["unit"])
            if node is None:
                continue
            text = (node.get("text") or "").strip()
            is_item = bool(sl.get("item"))
            if is_item:
                parent = units.get(sl["unit"].rsplit(".", 1)[0])
                head = next((s for s in slots.sentences((parent or {}).get("text") or "") if "각 호" in s or "각 목" in s), "")
                sentence, clause, ptext = head, head, (parent or {}).get("text") or ""
            else:
                found = locate(sl, text)
                if not found:
                    continue
                sentence, clause = found
                ptext = text
            norm = by_slot.get(sl["slot"])
            if norm and norm.get("src") != sl["unit"]:
                norm = None
            other = by_unit.get(sl["unit"], [])
            reason = skips.get((uid, sl["slot"]))
            outcome = (norm.get("kind") or "?") if norm else other[0] if other else f"skip:{reason}" if reason else "none"
            end = q5nlp.ending(slots._to_final(clause) if clause != sentence else clause)
            row = {"law": lawid, "art": uid, "slot": sl["slot"], "unit": sl["unit"], "item": is_item,
                   "hint": sl["hint"], "ending": end, "outcome": outcome, "other": sorted(set(other)),
                   "sentence": sentence, "clause": clause, "text": (text if is_item else "")}

            # conditions and exceptions
            sig = q5nlp.signals(sentence) | (q5nlp.signals(text) - {"proviso"} if is_item else set())
            if sl.get("proviso") or (not is_item and re.search(r"(^|\s)다만,", text)
                                     and sl.get("proviso")):
                sig.add("proviso")
            row["signals"] = sorted(sig)
            following = [s for s in slots.sentences(ptext) if s.startswith("다만")]
            row["proviso_text"] = following[0] if "proviso" in sig and following else ""
            kids = [c for c in node.get("children") or [] if not (c.get("text") or "").startswith("삭제")]
            row["n_items"] = len(kids) if "list" in sig and not is_item else 0
            if norm:
                subj, cond, act = (norm.get(k) or "" for k in ("subject", "cond", "act"))
                exempt, alt = norm.get("exempt") or "", norm.get("alt") or ""
                body = " ".join((subj, cond, act, exempt, alt))
                row.update(subject=subj, cond=cond, act=act, exempt=exempt, alt=alt,
                           tgt=str(norm.get("tgt") or ""), obj=str(norm.get("obj") or ""), note=str(norm.get("note") or ""))
                row["has_cond"] = not trivial(cond)
                row["has_exc"] = bool(exempt.strip() and not trivial(exempt)) or "¬" in body
                row["n_or"] = (cond + exempt).count("∨")
                row["vacuous_act"] = act.strip() in ("⊥", "⊤", "") or bool(re.search(r"→\s*⊤", act))

                # who
                cand = subject_candidate(sentence, clause)
                subj_names = names(subj)
                all_names = names(body)
                row["text_subject"] = cand["text"] if cand else ""
                head = q5nlp.head_noun(cand["text"]) if cand else ""
                if head in q5nlp.NON_ACTOR:
                    who = "topic-not-an-actor"
                elif head:
                    if q5nlp.same_referent(head, subj_names):
                        who = "match"
                    elif q5nlp.same_referent(head, [vocab_gloss.get(n, "") for n in subj_names]):
                        who = "match-gloss"
                    elif q5nlp.same_referent(head, all_names):
                        who = "elsewhere-in-formula"
                    else:
                        who = "differs" if subj_names else "sym-no-subject"
                else:
                    if not subj_names:
                        who = "both-none"
                    elif any(q5nlp.compact(n) in q5nlp.compact(art_text) for n in subj_names):
                        who = "omitted-filled-from-article"
                    else:
                        who = "omitted-filled-not-in-article"
                row["who"] = who
                # what (을/를) and whom (에게)
                objs = role_candidates(clause, "object")
                o = q5nlp.head_noun(objs[-1]["text"]) if objs else ""
                if o and o not in q5nlp.NON_ACTOR:
                    row["text_object"] = objs[-1]["text"]
                    row["what"] = "match" if q5nlp.same_referent(o, all_names + [row["tgt"], row["obj"]]) else "differs"
                to = [c for c in role_candidates(clause, "target") if c["particle"] in ("에게", "께", "한테")]
                if to:
                    t = q5nlp.head_noun(to[-1]["text"])
                    row["text_recipient"] = to[-1]["text"]
                    slot_used = "상대방(" in body
                    named = q5nlp.same_referent(t, all_names + [row["tgt"]])
                    row["whom"] = ("role+name" if slot_used and named else "role-only" if slot_used
                                   else "name-only" if named else "absent")
            rows.append(row)
    return rows


def full_unit(law: str, item_id: str) -> str:
    """"A26_2.P1" / "A23.N1" / a full id → unit uid."""
    u = re.sub(r"\.N\d+$", "", item_id)
    return u if u.startswith("L") else f"{law}.{u}"


def load_sym(sym: Path):
    """(accepted article keys, (article, slot) → skip reason, law → merged sym items)."""
    accepted, skips = set(), {}
    with (sym / "answers.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("ok"):
                accepted.add(r["key"])
                for n in (r.get("answer") or {}).get("norms") or []:
                    if isinstance(n, dict) and n.get("skip"):
                        skips[(r["key"], n.get("slot"))] = str(n["skip"])
    laws = {}
    for p in sorted((sym / "lean").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        items = {"vocab": d.get("vocab") or [], "norms": defaultdict(list), "sanctions": defaultdict(list),
                 "deemings": defaultdict(list)}
        for kind in ("norms", "sanctions", "deemings"):
            for it in d.get(kind) or []:
                m = re.match(r"L\d+\.A\d+(?:_\d+)?", it.get("src") or "")
                if not m and it.get("id"):
                    # sanctions and deemings often carry only the law in src; the unit is in the id
                    it = {**it, "src": full_unit(d["law"], str(it["id"]))}
                    m = re.match(r"L\d+\.A\d+(?:_\d+)?", it["src"])
                if m:
                    items[kind][m.group(0)].append(it)
        laws[d["law"]] = items
    return accepted, skips, laws


def pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


def summarise(rows):
    conf = defaultdict(Counter)
    for r in rows:
        conf[r["ending"]][r["outcome"]] += 1
    agree = {}
    for e, exp in q5nlp.EXPECTED.items():
        c = conf.get(e, Counter())
        skipped = sum(v for k, v in c.items() if k.startswith("skip:"))
        have = sum(c.values()) - c["none"] - skipped
        agree[e] = {"slots": sum(c.values()), "with_sym": have, "agree": sum(c[k] for k in exp),
                    "agree_pct": pct(sum(c[k] for k in exp), have), "skipped": skipped, "no_sym": c["none"]}
    norms = [r for r in rows if "has_cond" in r]
    drop = {}
    for sig, test in (("condition", lambda r: not r["has_cond"] and len(names(r["subject"])) <= 1),
                      ("proviso", lambda r: not r["has_exc"]),
                      ("exception", lambda r: not r["has_exc"]),
                      ("list", lambda r: r["n_items"] >= 2 and r["n_or"] == 0),
                      ("override", lambda r: not r["has_exc"])):
        base = [r for r in norms if sig in r["signals"] and not (sig == "list" and r["n_items"] < 2)]
        hit = [r for r in base if test(r)]
        drop[sig] = {"norms": len(base), "candidates": len(hit), "pct": pct(len(hit), len(base))}
    stats = {"slots": len(rows), "norms": len(norms), "ending_agreement": agree, "dropped": drop,
             "vacuous_act": dict(Counter(r["outcome"] for r in norms if r["vacuous_act"])),
             "who": dict(Counter(r["who"] for r in norms)),
             "what": dict(Counter(r["what"] for r in norms if "what" in r)),
             "whom": dict(Counter(r["whom"] for r in norms if "whom" in r)),
             "pipa_actor_outside_pipa": sum(1 for r in norms if r["law"] not in ("L011357",)
                                            and "개인정보처리자" in r["subject"]
                                            and "개인정보" not in r["sentence"])}
    return conf, stats


def classes(rows):
    """Candidate classes to hand-check: name → rows."""
    norms = [r for r in rows if "has_cond" in r]
    out = {}
    out["kind-disagrees"] = [r for r in rows if r["ending"] in q5nlp.EXPECTED and r["outcome"] != "none"
                             and not r["outcome"].startswith("skip:") and r["outcome"] not in q5nlp.EXPECTED[r["ending"]]]
    out["drop-proviso"] = [r for r in norms if "proviso" in r["signals"] and not r["has_exc"]]
    out["drop-condition"] = [r for r in norms if "condition" in r["signals"] and not r["has_cond"]
                             and len(names(r["subject"])) <= 1]
    out["drop-exception"] = [r for r in norms if "exception" in r["signals"] and not r["has_exc"]]
    out["who-differs"] = [r for r in norms if r["who"] == "differs"]
    out["who-omitted-not-in-article"] = [r for r in norms if r["who"] == "omitted-filled-not-in-article"]
    out["what-differs"] = [r for r in norms if r.get("what") == "differs"]
    return out


def sample_md(cls, n):
    lines = []
    for name, rs in cls.items():
        lines.append(f"\n## {name} ({len(rs)} rows, {min(n, len(rs))} sampled, seed {SEED})\n")
        for i, r in enumerate(random.Random(SEED).sample(rs, min(n, len(rs))), 1):
            lines.append(f"{i}. {r['unit']} {r['slot']} ending={r['ending']} sym={r['outcome']} item={r['item']}")
            lines.append(f"   T: {r['clause'] if name.startswith('who') or name.startswith('what') or name == 'kind-disagrees' else r['sentence']}")
            if r["item"]:
                lines.append(f"   item: {r['text']}")
            if name == "drop-proviso":
                lines.append(f"   P: {r['proviso_text']}")
            if name.startswith("who") or name.startswith("drop"):
                lines.append(f"   text_subject={r.get('text_subject')} | S: {r.get('subject')} | C: {r.get('cond')} | X: {r.get('exempt')}")
            if name.startswith("what"):
                lines.append(f"   text_object={r.get('text_object')} | tgt={r.get('tgt')} obj={r.get('obj')} | A: {r.get('act')}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sym", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sample", type=int, default=25)
    a = ap.parse_args()
    accepted, skips, laws = load_sym(a.sym)
    jobs = []
    for lawid, items in laws.items():
        keys = {k for k in accepted if k.startswith(lawid + ".")}
        if keys and (a.out / "parsed" / f"{lawid}.json").is_file():
            jobs.append((lawid, keys, items, {k: v for k, v in skips.items() if k[0] in keys}, a.out))
    data = runio.workspace() / "data"
    with runio.Run("q5-compare", params={"sym": str(a.sym), "out": str(a.out), "seed": SEED, "sample": a.sample},
                   inputs=[a.sym / "answers.jsonl", a.out / "laws.jsonl", a.out / "units.jsonl"],
                   corpora=runio.pins(data)) as run:
        with Pool(a.workers) as pool:
            rows = [r for rs in pool.map(do_law, jobs, chunksize=4) for r in rs]
        conf, stats = summarise(rows)
        stats["accepted_articles"] = len(accepted)
        run.stats = stats
        with (run.dir / "rows.jsonl").open("w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        cols = [k for k, _ in Counter(r["outcome"] for r in rows).most_common(18)]
        tsv = ["ending\ttotal\t" + "\t".join(cols) + "\tothers"]
        for e, c in sorted(conf.items(), key=lambda x: -sum(x[1].values())):
            tsv.append(f"{e}\t{sum(c.values())}\t" + "\t".join(str(c[k]) for k in cols)
                       + f"\t{sum(v for k, v in c.items() if k not in cols)}")
        (run.dir / "confusion.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
        (run.dir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
        cls = classes(rows)
        for name, rs in cls.items():
            with (run.dir / f"candidates-{name}.tsv").open("w", encoding="utf-8") as fh:
                fh.write("unit\tslot\tending\tsym\tsentence\n")
                for r in rs:
                    fh.write(f"{r['unit']}\t{r['slot']}\t{r['ending']}\t{r['outcome']}\t{r['sentence']}\n")
        (run.dir / "samples.md").write_text(sample_md(cls, a.sample), encoding="utf-8")
    print(run.dir)
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    print("\n".join(tsv))


if __name__ == "__main__":
    main()
