# SPDX-License-Identifier: Apache-2.0
"""Q2.4 word flow (source → clauses → sym → Lean) and Q2.5 glossary candidates."""
from __future__ import annotations

import importlib.util
import math
import os
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .grounding import norm
from .q2data import Answers, Corpus, Lean, formulas, symbols
from .runio import ROOT
from .stagerun import write_jsonl, write_text

NOUNS = ("NNG", "NNP", "SL")
MIN_ARTICLES, MIN_Z = 50, 3.0
STAGES = ("source", "clauses", "sym", "lean")


def log_odds_z(a: int, na: int, b: int, nb: int, prior: float, nprior: float) -> float:
    """z of the log-odds of a word in corpus A against corpus B, with an informative Dirichlet prior."""
    la = math.log((a + prior) / (na + nprior - a - prior))
    lb = math.log((b + prior) / (nb + nprior - b - prior))
    return (la - lb) / math.sqrt(1 / (a + prior) + 1 / (b + prior))


def stage_texts(key: str, e: dict, lean: Lean) -> tuple[str, str, str]:
    """(sym, lean, definitions) of one accepted article as flat strings.

    sym: symbol names, quoted phrases, definition bodies and tgt/obj phrases of the answer.
    lean: identifiers in the formulas that reach the .lean file (tgt/obj are only comments there).
    definitions: the gloss / phrase / def of each symbol used — where a vanished word may have gone."""
    law = key.split(".")[0]
    vocab = lean.vocab.get(lean.group_of_law.get(law, law), {})
    items = lean.items.get(key, ())
    used = symbols([t for k, it in items for t in formulas(k, it)])
    declared = {v.get("name") for v in e.get("new_vocab") or []}
    bodies = [str(vocab[n].get("def") or "") for n in used if n in vocab]
    lean_words = used | declared | symbols(bodies)
    sym_words = set(lean_words)
    for n in e["answer"].get("norms") or []:
        if isinstance(n, dict):
            sym_words |= {str(n.get(k) or "") for k in ("tgt", "obj")}
    sym_words |= {str(vocab[n].get("phrase") or "") for n in used | declared if n in vocab}
    defs = [str(vocab[n].get(k) or "") for n in used | declared if n in vocab for k in ("gloss", "phrase", "def", "what")]
    flat = lambda xs: "\x00".join(norm(x) for x in sorted(xs))  # noqa: E731
    return flat(sym_words), flat(lean_words), flat(defs)


def clause_text(texts: list[str]) -> str:
    """What the clause split keeps: role candidate spans and clause predicates."""
    from lawlean.nlp.clauses import analyze
    out = []
    for t in texts:
        for cl in analyze(t):
            if cl["predicate"]:
                out.append(cl["predicate"]["noun"] or cl["predicate"]["lemma"])
            out += [t[c["start"]:c["end"]] for c in cl["candidates"]]
    return "\x00".join(norm(x) for x in out)


def clusters(out: Path, work: Path) -> dict[str, list[str]]:
    """head term → member terms, from 08_term_clusters run on a scratch copy of the inputs."""
    (work / "terms").mkdir(parents=True, exist_ok=True)
    for name in ("units.jsonl", "laws.jsonl"):
        if not (work / name).exists():
            try:
                os.link(out / name, work / name)    # 08 only reads it
            except OSError:
                shutil.copy2(out / name, work / name)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "08_term_clusters.py"), "--out", str(work)],
                   check=True, capture_output=True, env={**os.environ, "PYTHONUTF8": "1"})
    fam: dict[str, list[str]] = defaultdict(list)
    for line in (work / "terms" / "terms.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        f = line.split("\t")
        if len(f) > 5:
            fam[f[5] or f[0]].append(f[0])
    return dict(fam)


def flow(sr, ans: Answers, corpus: Corpus, lean: Lean, out: Path) -> dict:
    from lawlean.nlp.clauses import kiwi
    keys = sorted(k for k in ans.accepted if corpus.article.get(k))
    df = {s: Counter() for s in STAGES}
    vanished, absorbed, st = Counter(), Counter(), Counter()
    texts = (corpus.text(k) for k in keys)
    for i, (key, toks) in enumerate(zip(keys, kiwi().tokenize(texts))):
        words = {t.form for t in toks if t.tag.split("-")[0] in NOUNS and len(t.form) >= 2}
        sym, lean_, defs = stage_texts(key, ans.accepted[key], lean)
        cl = clause_text([t for _, t in corpus.units.get(key, []) if t])
        used_defs = "\x00".join(norm(corpus.terms[x].get("definition_text") or "")
                                for x in corpus.used_terms.get(key, ()) if x in corpus.terms)
        for w in words:
            f = norm(w)
            df["source"][w] += 1
            df["clauses"][w] += f in cl
            df["sym"][w] += f in sym
            df["lean"][w] += f in lean_
            if f not in sym:
                vanished[w] += 1
                absorbed[w] += f in defs or f in used_defs
        st["articles"] += 1
        if i % 10000 == 0:
            print(f"  word flow {i:,}/{len(keys):,}", file=sys.stderr)
    for s in STAGES:
        st[f"{s}_word_occurrences"] = sum(df[s].values())
    st["vanished_occurrences"] = sum(vanished.values())
    st["absorbed_occurrences"] = sum(absorbed.values())

    words = [w for w in df["source"] if df["source"][w] >= MIN_ARTICLES]
    n_src, n_sym = st["source_word_occurrences"], st["sym_word_occurrences"]
    rows = []
    for w in words:
        a, b = df["sym"][w], df["source"][w]
        prior = 1000 * (a + b) / (n_src + n_sym)
        rows.append({"word": w, **{s: df[s][w] for s in STAGES}, "vanished": vanished[w], "absorbed": absorbed[w],
                     "z_sym_vs_source": round(log_odds_z(a, n_sym, b, n_src, prior, 1000), 2)})
    rows.sort(key=lambda r: r["z_sym_vs_source"])
    fam_rows = []
    for head, members in clusters(out, sr.run.dir / "work").items():
        ms = {w for m in members for w in m.split() if w in df["source"]}
        src, sym = sum(df["source"][w] for w in ms), sum(df["sym"][w] for w in ms)
        if src < MIN_ARTICLES:
            continue
        prior = 1000 * (src + sym) / (n_src + n_sym)
        z = log_odds_z(sym, n_sym, src, n_src, min(prior, 500), 1000)
        if abs(z) >= MIN_Z:
            fam_rows.append({"cluster": head, "members": len(members), "source": src, "sym": sym,
                             "lean": sum(df["lean"][w] for w in ms), "vanished": sum(vanished[w] for w in ms),
                             "absorbed": sum(absorbed[w] for w in ms), "z_sym_vs_source": round(z, 2)})
    fam_rows.sort(key=lambda r: r["z_sym_vs_source"])
    write_jsonl(sr.output("word_flow.jsonl", "analysis"), rows)
    write_jsonl(sr.output("cluster_flow.jsonl", "analysis"), fam_rows)
    import duckdb
    db = sr.output("word_flow.duckdb", "analysis")
    con = duckdb.connect(str(db))
    for table, name in (("word_flow", "word_flow.jsonl"), ("cluster_flow", "cluster_flow.jsonl")):
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_json_auto(?)", [str(sr.run.dir / name)])
    con.close()
    md = ["# Word flow: source → clauses → sym → Lean", "",
          "Unit: accepted articles containing the noun (a stage keeps it when the word occurs in that stage's text of "
          "the same article). sym includes tgt/obj phrases; Lean only the identifiers. absorbed = vanished from sym "
          "but present in a gloss/phrase/def of a symbol used there or in a definition the article uses.", "",
          ", ".join(f"{k} {v:,}" for k, v in st.items()), ""]
    for s in STAGES:
        md += [f"Top 25 words, {s}: " + ", ".join(f"{w} {c:,}" for w, c in df[s].most_common(25)), ""]
    head = ["| word | source | clauses | sym | lean | absorbed/vanished | z |", "|---|---|---|---|---|---|---|"]
    line = lambda r: (f"| {r['word']} | {r['source']:,} | {r['clauses']:,} | {r['sym']:,} | {r['lean']:,} | "  # noqa: E731
                      f"{r['absorbed']:,}/{r['vanished']:,} | {r['z_sym_vs_source']} |")
    md += ["## Most under-represented in sym (z)", "", *head, *map(line, rows[:50]), ""]
    md += ["## Never in Lean (most frequent)", "", *head,
           *map(line, sorted((r for r in rows if not r["lean"]), key=lambda r: -r["source"])[:30]), ""]
    md += [f"## Clusters with |z| ≥ {MIN_Z} (head term family)", "",
           "| cluster | members | source | sym | lean | absorbed/vanished | z |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['cluster']} | {r['members']} | {r['source']:,} | {r['sym']:,} | {r['lean']:,} | "
           f"{r['absorbed']:,}/{r['vanished']:,} | {r['z_sym_vs_source']} |"
           for r in fam_rows[:40] + fam_rows[40:][-15:]]
    write_text(sr.output("word_flow_report.md", "analysis"), md)
    return {"counts": dict(st, words=len(rows), clusters=len(fam_rows))}


def glossary(sr, corpus: Corpus, lean: Lean, vocab_path: Path, top: int = 500, per_word: int = 10) -> dict:
    """Frequent sym words with their definition status, one row per word and law group (senses are not merged)."""
    uses: dict[str, Counter] = defaultdict(Counter)        # word → group → articles
    for a, items in lean.items.items():
        law = a.split(".")[0]
        g = lean.group_of_law.get(law, law)
        for n in symbols([t for k, it in items for t in formulas(k, it)]):
            uses[n][g] += 1
    defs: dict[str, dict[str, dict]] = defaultdict(dict)   # word → law → 02 definition
    for t in corpus.terms.values():
        if t.get("form") != "delegation_fill":
            key = norm(t["term"])
            if t["law_uid"] not in defs[key] or t.get("definition_text"):
                defs[key][t["law_uid"]] = t
    group_laws: dict[str, set[str]] = defaultdict(set)
    for law, g in lean.group_of_law.items():
        group_laws[g].add(law)
    clean = lambda s: " ".join(str(s or "").split())[:100]  # noqa: E731
    ranked = sorted(uses, key=lambda w: (-sum(uses[w].values()), w))[:top]
    lines = ["word\tuses\tn_groups\tgroup\tgroup_title\tgroup_uses\tstatus\tkind\tsense\tflag"]
    st = Counter(words=len(ranked))
    for w in ranked:
        d = defs.get(norm(w), {})
        for g, n in sorted(uses[w].items(), key=lambda kv: (-kv[1], kv[0]))[:per_word]:
            v = lean.vocab.get(g, {}).get(w, {})
            own = next((d[x] for x in sorted(group_laws[g] | {g}) if x in d), None)
            status = "defined_here" if own else "defined_elsewhere_only" if d else "undefined"
            sense = (own or {}).get("definition_text") or (v.get("def") or v.get("gloss") or v.get("phrase"))
            flag = ("undefined_do_not_merge" if status != "defined_here" and len(uses[w]) > 1 else "")
            if status == "defined_here" and len(d) > 1:
                flag = "senses_differ_by_law"
            st[status] += 1
            lines.append("\t".join(map(clean, (w, sum(uses[w].values()), len(uses[w]), g,
                                               corpus.laws.get(g, {}).get("title"), n, status, v.get("kind"),
                                               sense, flag))))
    st["rows"] = len(lines) - 1
    write_text(sr.output("glossary_candidates.tsv", "analysis"), lines)
    write_text(vocab_path, lines)
    return {"counts": dict(st)}
