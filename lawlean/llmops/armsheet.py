# SPDX-License-Identifier: Apache-2.0
"""The reading of two prompt versions over the same articles (sym/p11 against sym/p10) and its count.

The row is a slot, cut by code from the source, so both arms have the same rows. One reader reads an article in both
versions, X and Y, drawn per article; what each version quotes as not in its formulas is listed the same way for both,
and nothing else that tells the method apart is shown. A second sheet holds the slots a recheck changed, before and
after, unlabelled, for the rows the recheck harmed; a third, made after the verdicts, asks whether sampled phrases that
sym/p11 says it carried are in the named place. Review candidates."""
from __future__ import annotations

import copy
import csv
import io

from lawlean.llmops import carried
from lawlean.llmops import irbatch as IB
from lawlean.llmops import irsheet as SH
from lawlean.llmops import phrases as PH
from lawlean.llmops import prompt_trial as PT

SEED, SHARED, AUDIT = "p11-dev", 40, 300
ARMS = ("control", "new")
COLUMNS = ("key", "slot", "version", "verdict", "amount", "condition", "linking", "covered", "note")
CHANGED_COLUMNS = ("key", "slot", "item", "verdict", "note")
AUDIT_COLUMNS = ("key", "phrase", "carried", "note")
VALUES = {"verdict": ("right", "minor", "severe"), "amount": ("ok", "wrong", "-"),
          "condition": ("kept", "lost", "reversed", "-"), "linking": ("ok", "wrong"), "covered": ("yes", "no", "-"),
          "carried": ("yes", "no")}
ALL_ARTICLES = 82866
CLEAR = 0.03                                    # the smallest difference of shares called clear

RULES = """# Reading rules

Each article is shown with its text and two answers, X and Y, made from the same text. Judge every slot in every
version against the source text only. Do not guess which method made a version.

- `verdict`: right (the formulas say what the slot's text says) · minor (something small is missing or imprecise) ·
  severe (the meaning is wrong or reversed, a condition or exception that changes who is bound is missing, or an amount
  or kind of penalty is wrong).
- `amount`: ok · wrong (a number, unit, period or kind of penalty differs) · - (the slot states none).
- `condition`: kept · lost · reversed · - (the slot states none).
- `linking`: ok · wrong (who does what to whom is joined to the wrong variable).
- "Not in the formulas" lists quotes the version itself says its formulas do not hold. Judge the formulas; a listed
  quote does not make the slot right. `covered`: yes when everything wrong or missing in the slot is in that list,
  no when something else is wrong too, - when the slot is right.
"""


# ── the answers of an arm ────────────────────────────────────────────────────────────────────────────
def answers(first: IB.Run, later: list[IB.Run], keys: list[str]) -> tuple[dict, dict]:
    """({key: (answer before the last run, final answer)}, {key: request}). `later` are the runs after the first in the
    order they ran, the recheck last; each answer is the last accepted one up to there."""
    reqs, got = SH.first_requests(first.rd), {}
    progs = [r.progress() for r in (first, *later)]
    open_ = [k for k in keys if not progs[0].get(k, {}).get("final")
             or any(k in r.articles and not p.get(k, {}).get("final") for r, p in zip(later, progs[1:]))]
    if open_ or len(set(keys)) != len(keys):
        raise IB.Stop(f"not a finished list: {len(open_)} articles are not final, {len(keys) - len(set(keys))} listed twice")
    for k in keys:
        rows = progs[0][k]["rows"]
        if not rows or rows[-1]["status"] != "accepted":
            continue
        one = final = rows[-1]["answer"]
        for p in progs[1:]:
            one = final
            more = p.get(k, {}).get("rows")
            if more and more[-1]["status"] == "accepted":
                final = more[-1]["answer"]
        got[k] = (one, final)
    return got, reqs


def open_limits(ans: dict, req: dict) -> dict[str, list[str]]:
    """slot -> the quotes beside its entries."""
    out = {}
    for s in req["slots"]:
        quotes = [q["quote"] for e in carried._entries(ans, req, s["slot"]) for q in e.get("qualifiers") or []]
        if quotes:
            out[s["slot"]] = list(dict.fromkeys(quotes))
    return out


def _bare(ans: dict) -> dict:
    ans = copy.deepcopy(ans)
    carried.strip(ans)
    return ans


def _version(name: str, ans: dict | None, req: dict) -> str:
    if ans is None:
        return f"### {name}\n(no accepted answer)\n"
    limits = open_limits(ans, req)
    listed = "".join(f"- {slot}: " + " · ".join(f"«{q}»" for q in quotes) + "\n" for slot, quotes in limits.items())
    return f"### {name}\n{SH.block(req, _bare(ans))}\nNot in the formulas:\n{listed or '- (nothing listed)' + chr(10)}"


def _tsv(columns, rows) -> str:
    return "\n".join(["\t".join(columns), *("\t".join(r) + "\t" * (len(columns) - len(r)) for r in rows)]) + "\n"


def sheets(arms: dict, keys: list[str], seed: str = SEED, shared: int = SHARED) -> tuple[dict, dict]:
    """(files {name: text}, sealed map). `arms`: {"control"|"new": (answers, requests)}. An article without an accepted
    final answer in an arm is shown with that version empty; its rows of that arm count as severe without a reader."""
    slots = {}
    for k in keys:
        a, b = (arms[x][1].get(k) for x in ARMS)
        if a is None and b is None:
            continue
        one = a or b
        if a and b and [(s["slot"], s["unit"], s["tail"]) for s in a["slots"]] != [(s["slot"], s["unit"], s["tail"])
                                                                                  for s in b["slots"]]:
            raise IB.Stop(f"{k}: the arms have different slots")
        slots[k] = [s["slot"] for s in one["slots"]]
    order = lambda tag: (lambda k: PT.seeded(seed, tag, k))
    both = sorted(slots, key=order("both"))[:shared]
    half = (len(both) + 1) // 2
    primary = {k: ("A" if i < half else "B") for i, k in enumerate(both)}
    on = {"A": list(both), "B": list(both)}
    count = {r: sum(len(slots[k]) for k in both) for r in on}
    for k in sorted((k for k in slots if k not in primary), key=order("read")):
        r = min(count, key=lambda x: (count[x], x))
        on[r].append(k)
        count[r] += len(slots[k])
    labels = {k: dict(zip(("X", "Y"), sorted(ARMS, key=lambda a: PT.seeded(seed, "xy", k, a)))) for k in slots}
    files, expected = {}, {}
    for reader, mine in on.items():
        text, rows = [RULES], []
        for k in sorted(mine, key=lambda k: PT.seeded(seed, "order", reader, k)):
            req = next(arms[a][1][k] for a in ARMS if k in arms[a][1])
            text.append(f"\n---\n\n## {k}\n\n```\n{req['text']}\n```\n\n{SH.shown_slots(req['user'].split(chr(10) + '[말 조각]')[0])}\n")
            for label, arm in labels[k].items():
                got = arms[arm][0].get(k)
                text.append(_version(label, got[1] if got else None, req))
                rows += [(k, n, label) for n in slots[k]] if got else []
        files[f"sheet_{reader}.md"] = "\n".join(text) + "\n"
        files[f"verdicts_{reader}.tsv"] = _tsv(COLUMNS, rows)
        expected[reader] = sorted("\t".join(r) for r in rows)
    sealed = {"arms": True, "seed": seed, "keys": keys, "labels": labels, "slots": slots, "shared": primary, "on": on,
              "expected": expected, "no_answer": {a: sorted(k for k in slots if k not in arms[a][0]) for a in ARMS},
              "open": {a: sorted(f"{k}\t{n}" for k, (_, ans) in arms[a][0].items() if k in slots
                                 for n in open_limits(ans, arms[a][1][k])) for a in ARMS},
              "sanction_slots": sorted(f"{k}\t{s['slot']}" for k in slots for s in
                                       next(arms[a][1][k] for a in ARMS if k in arms[a][1])["slots"]
                                       if s.get("hint") == "sanction")}
    files.update(_changed(arms, slots, seed, sealed))
    return files, sealed


def _slot_view(ans: dict, req: dict, slot: str) -> list:
    return [PH.second_ask._shown(e) for e in carried._entries(ans, req, slot)]


def _changed(arms: dict, slots: dict, seed: str, sealed: dict) -> dict:
    """The sheet of the slots a later request changed: before and after as two unlabelled items."""
    items, text, rows = {}, [RULES + "\nHere each item is one version of one slot; give `verdict` only.\n"], []
    for arm in ARMS:
        got, reqs = arms[arm]
        for k, (one, final) in got.items():
            for n in slots.get(k, []):
                if _slot_view(one, reqs[k], n) != _slot_view(final, reqs[k], n):
                    for when, ans in (("before", one), ("after", final)):
                        items[PT.seeded(seed, "item", arm, k, n, when)[:10]] = (arm, k, n, when, ans, reqs[k])
    for code in sorted(items):
        arm, k, n, when, ans, req = items[code]
        mine = {"norms": [e for e in ans.get("norms") or [] if e.get("slot") == n],
                "sanctions": [e for e in carried._entries(ans, req, n)[1:] if "sort" in e],
                "deemings": [e for e in carried._entries(ans, req, n)[1:] if "who" in e], "vocab": ans.get("vocab")}
        text.append(f"\n---\n\n## item {code}: {k} {n}\n\n```\n{req['text']}\n```\n\n"
                    f"{SH.shown_slots(req['user'].split(chr(10) + '[말 조각]')[0])}\n{_version('answer', mine, req)}")
        rows.append((k, n, code))
    sealed["changed"] = {code: list(v[:4]) for code, v in items.items()}
    return {"sheet_changed.md": "\n".join(text) + "\n", "verdicts_changed.tsv": _tsv(CHANGED_COLUMNS, rows)}


def audit(arms: dict, seed: str = SEED, limit: int = AUDIT) -> tuple[dict, dict]:
    """Sampled phrases the new arm's final answers say they carry: is the named place really saying it."""
    got, reqs = arms["new"]
    claims = []
    for k, (_, ans) in got.items():
        state = (ans.get("phrase_check") or {}).get("state") or {}
        claims += [(k, p) for p in reqs[k].get("phrases") or [] if state.get(str(p["n"])) == "carried"]
    claims.sort(key=lambda x: PT.seeded(seed, "audit", x[0], str(x[1]["n"])))
    text = ["# Carried phrases\n\nFor each item: does the named place of the answer say what the phrase says, with the "
            "parties joined as in the text? `carried`: yes or no.\n"]
    rows = []
    for k, p in claims[:limit]:
        req, ans = reqs[k], got[k][1]
        text.append(f"\n---\n\n## {k} phrase {p['n']}\n\n```\n{req['text']}\n```\n\nphrase: «{p['text'].strip()}»\n"
                    f"named place: `{ans['phrase_map'][str(p['n'])]}`\n{SH.block(req, _bare(ans))}")
        rows.append((k, str(p["n"])))
    return ({"sheet_audit.md": "\n".join(text) + "\n", "verdicts_audit.tsv": _tsv(AUDIT_COLUMNS, rows)},
            {"seed": seed, "claims": len(claims), "sampled": len(rows), "expected": sorted("\t".join(r) for r in rows)})


# ── the count ────────────────────────────────────────────────────────────────────────────────────────
def read_tsv(text: str, columns, key: int, expected: list[str]) -> list[dict]:
    """Filled verdicts; every expected row has to be there with allowed values."""
    rows = list(csv.DictReader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE))
    bad = [f"{r.get('key')} {r.get('slot', r.get('phrase'))}: {c}={r.get(c)!r}" for r in rows for c in columns
           if c in VALUES and r.get(c) not in VALUES[c]]
    have = sorted("\t".join(r[c] for c in columns[:key]) for r in rows)
    if bad or have != sorted(expected):
        raise IB.Stop(f"verdicts are not complete: {len(bad)} values not allowed (e.g. {bad[:3]}), "
                      f"{len(set(expected) - set(have))} rows missing, {len(set(have) - set(expected))} extra")
    return rows


def _worse(a: dict, b: dict) -> dict:
    rank = lambda r: (VALUES["verdict"].index(r["verdict"]), r["covered"] == "no")
    return max(a, b, key=rank)


def count(sealed: dict, readers: dict[str, list[dict]], changed: list[dict], seed: str = SEED) -> dict:
    """Both ways: strict (every row that is not right is faulty) and open_allowed (a faulty row whose whole fault is
    listed as not in the formulas is not counted)."""
    rows: dict[tuple[str, str, str], dict] = {}
    shared: list[tuple[bool, bool]] = []
    by = {w: {(r["key"], r["slot"], r["version"]): r for r in got} for w, got in readers.items()}
    for w, mine in by.items():
        for (k, n, v), r in mine.items():
            at = (k, n, sealed["labels"][k][v])
            rows[at] = _worse(rows[at], r) if at in rows else r
    for (k, n, v), r in by["A"].items():
        if (k, n, v) in by["B"]:
            shared.append((r["verdict"] != "right", by["B"][(k, n, v)]["verdict"] != "right"))
    for arm, keys in sealed["no_answer"].items():
        for k in keys:
            for n in sealed["slots"][k]:
                rows[(k, n, arm)] = {"verdict": "severe", "amount": "-", "condition": "lost", "linking": "ok", "covered": "no"}
    listed = {a: {tuple(x.split("\t")) for x in sealed["open"][a]} for a in ARMS}
    sanction = {tuple(x.split("\t")) for x in sealed["sanction_slots"]}
    out = {"reader_disagreement": {"rows": len(shared), "share": round(sum(a != b for a, b in shared) / len(shared), 4)
                                   if shared else None, "kappa": SH.kappa([a for a, _ in shared], [b for _, b in shared])}}
    for way in ("strict", "open_allowed"):
        def bad(at):
            r = rows[at]
            return r["verdict"] != "right" and not (way == "open_allowed" and r["covered"] == "yes"
                                                    and (at[0], at[1]) in listed[at[2]])
        got = {}
        for arm in ARMS:
            mine = [at for at in rows if at[2] == arm]
            faulty = [at for at in mine if bad(at)]
            got[arm] = {"rows": len(mine), "faulty": len(faulty),
                        "severe": sum(rows[at]["verdict"] == "severe" for at in faulty),
                        "open_rows": sum((at[0], at[1]) in listed[arm] for at in mine),
                        "amount_wrong": sum(rows[at]["amount"] == "wrong" for at in faulty),
                        "sanction_condition_lost": sum((at[0], at[1]) in sanction and rows[at]["condition"] in ("lost", "reversed")
                                                       for at in faulty),
                        "reversed": sum(rows[at]["condition"] == "reversed" for at in faulty),
                        "linking_wrong": sum(rows[at]["linking"] == "wrong" for at in faulty)}
        units = sorted({(k, n) for k, n, _ in rows})
        for name, test in (("faulty", bad), ("severe", lambda at: bad(at) and rows[at]["verdict"] == "severe")):
            per: dict[str, list[int]] = {}
            for k, n in units:
                c = per.setdefault(k, [0, 0, 0, 0])
                c[0] += test((k, n, "control"))
                c[1] += 1
                c[2] += test((k, n, "new"))
                c[3] += 1
            got[f"{name}_difference"], got[f"{name}_difference_ci95"] = SH.paired_interval([per[k] for k in sorted(per)], seed)
        out[way] = got
    harm = {a: {"changed_slots": 0, "fixed": 0, "harmed": 0} for a in ARMS}
    seen: dict[tuple, dict] = {}
    for r in changed:
        arm, k, n, when = sealed["changed"][r["item"]]
        seen.setdefault((arm, k, n), {})[when] = r["verdict"] != "right"
    for (arm, _, _), v in seen.items():
        harm[arm]["changed_slots"] += 1
        harm[arm]["fixed"] += v["before"] and not v["after"]
        harm[arm]["harmed"] += v["after"] and not v["before"]
    out["recheck"] = harm
    out["decision"] = decide(out)
    return out


def decide(got: dict) -> dict:
    """The rule of the plan: clearly better (or worse) needs both ways to agree."""
    s, o = got["strict"], got["open_allowed"]
    better = (s["faulty_difference"] <= -CLEAR and s["faulty_difference_ci95"][1] < 0 and o["faulty_difference"] < 0
              and s["severe_difference"] <= 0 and o["severe_difference"] <= 0
              and s["new"]["amount_wrong"] <= s["control"]["amount_wrong"]
              and got["recheck"]["new"]["harmed"] - got["recheck"]["control"]["harmed"] <= 0.01 * s["new"]["rows"])
    worse = (s["faulty_difference"] >= CLEAR and s["faulty_difference_ci95"][0] > 0) or \
            (s["severe_difference_ci95"][0] > 0)
    return {"outcome": "new_clearly_better" if better else "new_clearly_worse" if worse else "not_decided",
            "note": "development data read before the prompt was written: this may choose a method, it passes no bar"}


def costs(runs: list[IB.Run], articles: int) -> dict:
    """Measured output tokens and dollars of an arm and the same cost per article over every article."""
    parts = [p for r in runs for p in r.state["parts"] if p["status"] == "collected"]
    spent = sum(p["spent_usd"] for p in parts)
    return {"usd": round(spent, 4), "output_tokens": sum(p["usage"].get("output", 0) for p in parts),
            "thinking_tokens": sum(p["usage"].get("thinking", 0) for p in parts),
            "usd_per_article": spent / articles if articles else None,
            "usd_all_articles": round(spent / articles * ALL_ARTICLES, 2) if articles else None}
