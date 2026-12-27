# SPDX-License-Identifier: Apache-2.0
"""Deontic accounting of a sym answer: every deontic ending of a unit is consumed by exactly one norm or skip slot, as
numbers are accounted for. No model is called; the labels are not needed.

The endings are found by the rows of `lawlean.nlp.modality` themselves (every match, not the class a clause inherits
from a later ending): obligation, prohibition, cannot, may, may+not. 간주 and 추정 are not deontic endings, and ~지
아니한다 is not one either.

An ending is a norm of its own only when it closes a clause: a final form (한다, 있다, 없다, 된다, 함) or a coordinating
connective (하며, 하고, 하되, 있으며, 있고, 있으나). These are not norms of their own, are only counted, and no slot
has to consume them:
  quoted         inside “…”, "…", ‘…’, 「…」 or 『…』
  parenthetical  inside (…)
  adnominal      할 수 있는, 할 수 없을, 하여야 할, 아니 되는
  embedded       any other continuation (수 있도록, 수 있다고, 있음을, 수 없으면, 한다는)
  condition      a connective that no slot splits at, without a comma, whose clause goes on to a condition head
                 (경우, 때, ~면, 자·것 with a particle)

Who consumes a norm ending:
  slot        the norm or skip slot whose clause it closes; a slot consumes only the ending that closes its clause, so a
              second duty inside one slot is unconsumed
  proviso     an ending in a 다만 sentence: the slot the proviso belongs to, if its norm carries an exception (exempt,
              alt, overrides or a negation) or is a skip
  list_items  the lead-in of a list whose items hold the norms: the item slots together, counted once
`unconsumed` (no norm or skip) and `double` (more than one norm or skip entry for the slot) are reported apart. Both are
review candidates, not errors.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from lawlean.annot import irscore
from lawlean.corpus import slots as slots_mod
from lawlean.nlp import modality
from lawlean.quality import coverage

DEONTIC = ("obligation", "prohibition", "cannot", "may", "may+not")
NON_NORM = ("quoted", "parenthetical", "adnominal", "embedded", "condition")
_RULES = [r for r in modality.RULES if r.within and r.cls in DEONTIC]
_WORD = re.compile(r"[가-힣]*")
# 수 있 / 수 없: what follows the stem
_STEM_FINAL = {"다", "습니다", "음"}
_STEM_CONNECT = {"으며", "며", "고", "되", "으되", "으나", "나", "지만"}
_STEM_ADNOMINAL = {"는", "을", "던"}
_CONNECT = re.compile(r"(하며|하고|하되|하나|되며|되고|되나)$")
_ADNOMINAL = re.compile(r"(할|되는)$")
_CONDITION = re.compile(r"경우|(?<![가-힣])때[에는까]|[하되으]면(?![가-힣])|(?<![가-힣])(?:자|것)[는은이가을를](?![가-힣])")
_PARENS = re.compile(r"\([^()]*\)")


def _depths(text: str) -> list[str]:
    """Per character: '' | 'quoted' | 'parenthetical'."""
    out, quote, paren, ascii_quote = [], 0, 0, False
    for ch in text:
        if ch in "“「『‘":
            quote += 1
        elif ch == "(":
            paren += 1
        out.append("quoted" if quote or ascii_quote else "parenthetical" if paren else "")
        if ch in "”」』’":
            quote = max(0, quote - 1)
        elif ch == ")":
            paren = max(0, paren - 1)
        elif ch == '"':
            ascii_quote = not ascii_quote
    return out


def _form(rule, matched: str, rest: str) -> str:
    if rule.cls in ("may", "may+not") or matched.endswith(("없", "있")):
        if rest in _STEM_FINAL:
            return "final"
        if rest in _STEM_CONNECT:
            return "connective"
        return "adnominal" if rest in _STEM_ADNOMINAL else "embedded"
    if rest:
        return "embedded"
    return "connective" if _CONNECT.search(matched) else "adnominal" if _ADNOMINAL.search(matched) else "final"


def endings(text: str) -> list[dict]:
    """Every deontic ending of a unit text, in order: {start, end, form_end, cls, rule, kind, comma, condition_follows}.
    `kind` is final, connective or one of NON_NORM (never `condition`: that needs the slots)."""
    found: list[tuple] = []
    for rule in _RULES:                     # an earlier row wins where two overlap (may+not over may), as in find()
        for m in rule.within.finditer(text):
            if not any(m.start() < e and s < m.end() for s, e, _, _ in found):
                found.append((m.start(), m.end(), rule, m.group(0)))
    depth = _depths(text)
    out = []
    for start, end, rule, matched in sorted(found, key=lambda x: x[0]):
        rest = _WORD.match(text, end).group(0)
        form_end = end + len(rest)
        kind = depth[start] or _form(rule, matched, rest)
        after = text[form_end:]
        clause = re.split(r"[,.]", _PARENS.sub("", after), maxsplit=1)[0]
        out.append({"start": start, "end": end, "form_end": form_end, "cls": rule.cls, "rule": rule.id, "kind": kind,
                    "comma": after.lstrip().startswith(","), "condition_follows": bool(_CONDITION.search(clause))})
    return out


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    out, p = [], 0
    for s in slots_mod.sentences(text):
        b = text.find(s, p)
        if b >= 0:
            out.append((b, b + len(s)))
            p = b + len(s)
    return out


def _closes(span: dict, text: str, e: dict) -> bool:
    return (span["start"] <= e["start"] < span["end"]
            and not _PARENS.sub("", text[e["form_end"]:span["end"]]).strip(" .,·"))


def article_slot_spans(lid: str, art: dict, split: bool = False, provisos: bool = False) -> list[dict]:
    """irscore.slot_spans with the proviso and list-item flags of the slots."""
    flags = {s["slot"]: s for s in slots_mod.article_slots(lid, art, split, provisos)}
    return [dict(s, proviso=bool(flags[s["slot"]].get("proviso")), item=bool(flags[s["slot"]].get("item")))
            for s in irscore.slot_spans(lid, art, split, provisos)]


def account(lid: str, art: dict, norms: list[dict], seg: dict | None = None) -> dict:
    """Accounting of one article against the answer's `norms` list (norms and skips, by slot).
    → {"consumed": [...], "unconsumed": [...], "double": [...], "non_norm": {kind: n}}; each listed row holds uid,
    start, end, ending (the word as written), cls, and slot and reason where they apply."""
    spans = article_slot_spans(lid, art, **(seg or slots_mod.segmentation({"norms": norms})))
    entries: dict[str, list] = defaultdict(list)
    for n in norms or []:
        if isinstance(n, dict):
            entries[n.get("slot")].append(n)
    out: dict = {"consumed": [], "unconsumed": [], "double": [], "non_norm": Counter()}

    for unit in coverage.units(lid, art):
        uid, text = unit["uid"], unit["text"]
        if text.strip().startswith("삭제"):
            continue
        sentences = _sentence_spans(text)
        for e in endings(text):
            if e["kind"] in NON_NORM:
                out["non_norm"][e["kind"]] += 1
                continue
            row = {"uid": uid, "start": e["start"], "end": e["form_end"], "ending": text[e["start"]:e["form_end"]],
                   "cls": e["cls"]}
            own = [s for s in spans if s["uid"] == uid]
            closing = [s for s in own if s["text"] == text and _closes(s, text, e)]
            if closing:
                got = [x for s in closing for x in entries.get(s["slot"], ())]
                row["slot"] = " ".join(s["slot"] for s in closing)
                if len(got) == 1:
                    out["consumed"].append(dict(row, by="slot"))
                elif got:
                    out["double"].append(dict(row, reason=f"{len(got)} norm or skip entries"))
                else:
                    out["unconsumed"].append(dict(row, reason="slot_not_answered"))
                continue
            if e["kind"] == "connective" and not e["comma"] and e["condition_follows"]:
                out["non_norm"]["condition"] += 1
                continue
            a, b = next(((a, b) for a, b in sentences if a <= e["start"] < b), (0, len(text)))
            sentence = text[a:b]
            if sentence.startswith(("다만", "단,")):
                prev = [s for s in own if s["proviso"] and s["text"] == text and s["end"] <= a]
                got = entries.get(prev[-1]["slot"], []) if prev else []
                if got and (got[0].get("skip") or coverage._handles_exception(got[0])):
                    out["consumed"].append(dict(row, slot=prev[-1]["slot"], by="proviso"))
                else:
                    out["unconsumed"].append(dict(row, reason="proviso_not_carried" if prev else "no_slot"))
                continue
            items = [s for s in spans if s["item"] and s["uid"].startswith(uid + ".")]
            if items and "다음 각 " in sentence and not any(s["text"] == text and a < s["end"] <= b for s in own):
                if any(entries.get(s["slot"]) for s in items):
                    out["consumed"].append(dict(row, slot=" ".join(s["slot"] for s in items), by="list_items"))
                else:
                    out["unconsumed"].append(dict(row, reason="slot_not_answered"))
                continue
            inside = [s for s in own if s["text"] == text and s["start"] <= e["start"] < s["end"]]
            out["unconsumed"].append(dict(row, slot=inside[0]["slot"], reason="second_ending_in_slot") if inside
                                     else dict(row, reason="no_slot"))
    out["non_norm"] = dict(out["non_norm"])
    return out


def account_run(answers: dict[str, dict], articles: dict, progress=None) -> dict:
    """Accounting over the accepted rows of a sym run (`irscore.load_answers`, `irscore.read_articles`). An article whose
    slots no longer match the answer is listed in `skipped`."""
    res: dict = {"articles": 0, "consumed": 0, "unconsumed": [], "double": [], "non_norm": Counter(), "skipped": []}
    for i, (key, row) in enumerate(sorted(answers.items()), 1):
        if "unread" in (row.get("review_candidate"), (row.get("answer") or {}).get("review_candidate")):
            res["unread_review_candidates"] = res.get("unread_review_candidates", 0) + 1
        norms = (row.get("answer") or {}).get("norms") or []
        answered = [n.get("slot") for n in norms if isinstance(n, dict)]
        hit = None
        for lid, art in articles.get(key, []):
            want = [s["slot"] for s in slots_mod.article_slots(lid, art, **slots_mod.segmentation(row.get("answer")))]
            if list(dict.fromkeys(answered)) == want:          # a repeated slot is what `double` reports
                hit = lid, art
                break
        if hit is None:
            res["skipped"].append({"article": key, "reason": "slots_changed" if key in articles else "article_not_found"})
        else:
            got = account(*hit, norms, slots_mod.segmentation(row.get("answer")))
            res["articles"] += 1
            res["consumed"] += len(got["consumed"])
            res["non_norm"].update(got["non_norm"])
            for k in ("unconsumed", "double"):
                res[k] += [dict(x, article=key) for x in got[k]]
        if progress and (i % 500 == 0 or i == len(answers)):
            progress(i, len(answers))
    res["non_norm"] = dict(res["non_norm"])
    return res


def rerun_list(res: dict) -> list[dict]:
    """One row per unit with an unconsumed or doubly consumed ending, with the reason."""
    by: dict[str, dict[str, list]] = defaultdict(lambda: {"unconsumed": [], "double": []})
    for kind in ("unconsumed", "double"):
        for r in res[kind]:
            by[r["uid"]][kind].append(r)
    return [{"uid": u, "article": (v["unconsumed"] + v["double"])[0]["article"], "unconsumed": len(v["unconsumed"]),
             "double": len(v["double"]),
             "reason": " | ".join(f"{k} {r['ending']} ({r['reason']}{', ' + r['slot'] if r.get('slot') else ''})"
                                  for k in ("unconsumed", "double") for r in v[k])}
            for u, v in sorted(by.items())]
