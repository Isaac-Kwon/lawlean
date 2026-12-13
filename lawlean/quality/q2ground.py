# SPDX-License-Identifier: Apache-2.0
"""Q2.1: grounding over a whole sym run, ranked candidates, and where the ungrounded words come from."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from functools import lru_cache

from . import grounding
from .grounding import RE_ACTOR, RE_ATOM, Sources, check, norm
from .q2data import Answers, Corpus, Lean, art
from .stagerun import write_jsonl, write_text
from .runio import ROOT

# names only the instruction example (개인정보 보호법 제34조) has a reason to use: in a law without them they were
# carried over, even when their parts are grounded
EXAMPLE_ONLY = {"개인정보처리자", "정보주체", "통지불능사유", "통지갈음조치", "유출항목", "유출등", "지체없이"}


@lru_cache(maxsize=None)
def _morphs(s: str) -> tuple[str, ...]:
    from lawlean.nlp.clauses import kiwi
    return tuple(t.form for t in kiwi().tokenize(s) if t.tag.split("-")[0] in grounding._CONTENT)


grounding.morphemes = _morphs   # a term or text is analysed once per process


def merged(parts: list[Sources]) -> Sources:
    s = Sources.__new__(Sources)
    s.flat = "\x00".join(p.flat for p in parts)
    s.lemmas = set().union(*(p.lemmas for p in parts)) if parts else set()
    return s


def prompt_words(template: str) -> set[str]:
    """Words the cached instruction block itself puts in front of the model: the atoms and quoted phrases of
    its examples."""
    words = {n for n in RE_ATOM.findall(template) if re.search(r"[가-힣]", n)}
    words |= {w.strip() for w in re.findall(r'"([가-힣 ]{2,20})"', template)}
    return {w for w in words if w not in grounding.CORE_ROLES and len(norm(w)) >= 2
            and w not in ("기호", "이름", "식", "사건", "범위", "법", "보호위원회위원", "보호위원회")} | {"개인정보처리자"}


def origin(term: str, key: str, law: str, prompt: set[str], lean: Lean) -> str:
    """Where an ungrounded word can have come from (first match)."""
    if term in prompt:
        return "prompt_example"
    v = lean.vocab.get(lean.group_of_law.get(law, law), {}).get(term)
    if v is not None:
        src = art(v.get("src"))
        return "declared_here" if src == key else "group_lexicon" if src else "base_or_seed_lexicon"
    return "not_declared"


def tier(reasons: list[str]) -> int:
    """1: no usable answer, or an instruction-example word; 2: an actor or subject the law never names."""
    return 1 if {"rejected", "unanswered", "prompt_word"} & set(reasons) else 2


def run(sr, ans: Answers, corpus: Corpus, lean: Lean) -> dict:
    base = Sources(grounding.base_vocab())
    template = (ROOT / "prompts" / "task_sym.md").read_text(encoding="utf-8")
    prompt = prompt_words(template)

    @lru_cache(maxsize=None)
    def article_src(a: str) -> Sources:
        return Sources(corpus.article.get(a, []))

    @lru_cache(maxsize=None)
    def law_src(law: str) -> Sources:
        title = corpus.laws.get(law, {}).get("title") or ""
        return merged([base, Sources([title])] + [article_src(a) for a in corpus.law_articles.get(law, [])])

    @lru_cache(maxsize=None)
    def defs_src(law: str) -> Sources:
        return Sources([t["term"] + " " + (t.get("definition_text") or "") for t in corpus.law_terms.get(law, [])])

    rows, st, prompt_use = [], Counter(), defaultdict(Counter)
    carried: set[str] = set()
    for status, table in (("accepted", ans.accepted), ("rejected", ans.rejected)):
        for key, e in sorted(table.items()):
            law = key.split(".")[0]
            if not corpus.article.get(key):
                st[f"{status}_without_text"] += 1
                continue
            used = [corpus.terms[i] for i in corpus.used_terms.get(key, ()) if i in corpus.terms]
            cited = {(x.get("dst") or "").split(".")[0] for x in corpus.edges.get(key, ()) if x["kind"] == "ref"}
            src = merged([base, article_src(key), Sources([corpus.laws.get(law, {}).get("title") or ""]),
                          Sources([t["term"] + " " + (t.get("definition_text") or "") for t in used])]
                         + [defs_src(x) for x in sorted(cited - {law, ""})])
            st[f"{status}_articles"] += 1
            found = check(e["answer"], src, law_src(law))
            st[f"{status}_with_findings"] += bool(found)
            for f in found:
                term = f["term"]
                actor = f["field"] in ("subject", "act") and bool(RE_ACTOR.search(norm(term)))
                rows.append({"key": key, "law": law, "status": status, **f, "actor": actor,
                             "origin": origin(term, key, law, prompt, lean), "round": e["bcid"].split(":")[0]})
            # prompt words used by a law whose text never has them, grounded or not
            words = {n for nr in e["answer"].get("norms") or [] if isinstance(nr, dict)
                     for k in ("subject", "cond", "act", "exempt", "alt") for n in RE_ATOM.findall(str(nr.get(k) or ""))}
            for w in words & prompt:
                if norm(w) not in law_src(law).flat:
                    prompt_use[w][status] += 1
                    if w in EXAMPLE_ONLY:
                        carried.add(key)

    freq = Counter((r["term"]) for r in {(r["key"], r["term"]): r for r in rows}.values())
    for r in rows:
        r["freq"] = freq[r["term"]]
    rows.sort(key=lambda r: (not (r["actor"] and r["where"] == "not_in_law"), r["where"] != "not_in_law",
                             -r["freq"], r["key"], r["term"]))
    write_jsonl(sr.output("grounding.jsonl", "analysis"), rows)
    write_text(sr.output("candidates.tsv", "analysis"),
               ["law\tarticle\tterm\twhere\tfreq\tfield\tactor\torigin\tstatus"] +
               ["\t".join(str(r[k]) for k in ("law", "key", "term", "where", "freq", "field", "actor", "origin",
                                              "status")) for r in rows])

    acc = [r for r in rows if r["status"] == "accepted"]
    n_terms = Counter((r["where"], r["origin"]) for r in acc)
    nil = [r for r in rows if r["where"] == "not_in_law"]
    st.update(findings=len(rows), accepted_findings=len(acc),
              accepted_not_in_law=sum(r["where"] == "not_in_law" for r in acc),
              accepted_actor_not_in_law=sum(r["where"] == "not_in_law" and r["actor"] for r in acc))

    # B4.1 candidates from grounding
    rerun: dict[str, list[str]] = defaultdict(list)
    for k in ans.rejected:
        rerun[k].append("rejected")
    for k in ans.unanswered:
        rerun[k].append("unanswered")
    for k in sorted(carried & set(ans.accepted)):
        rerun[k].append("prompt_word")
    for r in acc:
        if r["where"] != "not_in_law":
            continue
        why = ("actor_not_in_law" if r["actor"] else "subject_not_in_law" if r["field"] == "subject" else "")
        if why and why not in rerun[r["key"]]:
            rerun[r["key"]].append(why)
    write_text(sr.output("b41_rerun.tsv", "analysis"),
               ["article\ttier\treasons"] + [f"{k}\t{tier(v)}\t{','.join(v)}"
                                  for k, v in sorted(rerun.items(), key=lambda kv: (tier(kv[1]), kv[0])) if v])
    reasons = Counter(x for v in rerun.values() for x in v)
    for t, c in Counter(tier(v) for v in rerun.values() if v).items():
        st[f"b41_tier{t}"] = c
    st["b41_articles"] = sum(bool(v) for v in rerun.values())
    for k, v in reasons.items():
        st[f"b41_{k}"] = v

    by_round = Counter()
    for k, e in ans.accepted.items():
        by_round[e["bcid"].split(":")[0]] += 1
    nil_round = Counter(r["round"] for r in {(r["key"]): r for r in acc if r["where"] == "not_in_law"}.values())
    top = Counter((r["law"], r["term"]) for r in nil)
    md = ["# Grounding report (review candidates, not errors)", "",
          "Counts: " + ", ".join(f"{k} {v:,}" for k, v in sorted(st.items())), "",
          "## Accepted answers by where the word is found and where it can have come from", "",
          "| where | origin | findings |", "|---|---|---|"]
    md += [f"| {a} | {b} | {c:,} |" for (a, b), c in n_terms.most_common()]
    md += ["", "## Words of the cached instruction examples used in laws whose text never has them", "",
           "| word | accepted articles | rejected articles |", "|---|---|---|"]
    md += [f"| {w} | {c['accepted']} | {c['rejected']} |"
           for w, c in sorted(prompt_use.items(), key=lambda kv: -sum(kv[1].values()))]
    md += ["", "Rejected articles are " + f"{len(ans.rejected):,} of {len(ans.rejected) + len(ans.accepted):,} answered;"
           " compare the two columns against that share.", "",
           "## Articles with a not_in_law word by batch round", "", "| round | with not_in_law | accepted |", "|---|---|---|"]
    md += [f"| {k} | {nil_round[k]:,} | {v:,} |" for k, v in sorted(by_round.items())]
    md += ["", "## Most frequent not_in_law words", "", "| word | articles |", "|---|---|"]
    md += [f"| {w} | {c:,} |" for w, c in Counter(r["term"] for r in {(r['key'], r['term']): r for r in nil}.values()).most_common(40)]
    md += ["", "## Actor names not in the law (first 60)", "", "| article | term | field | origin | status |",
           "|---|---|---|---|---|"]
    md += [f"| {r['key']} | {r['term']} | {r['field']} | {r['origin']} | {r['status']} |"
           for r in [r for r in nil if r["actor"]][:60]]
    md += ["", "## Law and word pairs (top 40)", "", "| law | word | findings |", "|---|---|---|"]
    md += [f"| {corpus.laws.get(x, {}).get('title', x)} | {w} | {c} |" for (x, w), c in top.most_common(40)]
    md += ["", "## L000167.A4 in this run", ""]
    md += [f"- {r['status']}: {r['field']} `{r['term']}` ({r['where']}, {r['origin']})"
           for r in rows if r["key"] == "L000167.A4"] or ["- no finding"]
    md += ["", "Sym run read only. Grounding sources: article text, law title, defined terms used by the article, "
           "definitions of cited laws, base vocabulary."]
    write_text(sr.output("grounding_report.md", "analysis"), md)
    return {"counts": dict(st), "rerun": {k: v for k, v in rerun.items() if v}}
