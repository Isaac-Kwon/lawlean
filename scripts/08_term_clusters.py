#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Frequent terms in the statutes and their clusters (before the sym vocabulary is built).

Korean particles: a trailing 조사 is stripped only when the corpus shows the remaining stem taking several
different endings (개인정보 / 개인정보를 / 개인정보의 / 개인정보가 …). When the same characters belong to the
word (회의, 조의, 사이, 수수료), the shorter stem is not attested with other endings, so the word is kept whole.
Every token's choice is written out (tokens.tsv) so the rule can be checked.

Clusters, two levels:
- variant: the same term spelled differently (spacing, ㆍ/·, 「」, josa) → one canonical form
- family: same head noun (shared ending of ≥ 3 chars: 보호책임자 ⊂ 개인정보 보호책임자) or near-identical

  python3 scripts/08_term_clusters.py --out out                       # all statutes
  python3 scripts/08_term_clusters.py --out out --law 개인정보 보호법 --top 300
Writes out/terms/: tokens.tsv, terms.tsv, clusters.md.
자주 쓰는 용어를 모으고 묶는다. 조사는 코퍼스에서 어간이 여러 조사와 함께 나올 때만 뗀다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402

# longest first: compound particles before their parts
JOSA = sorted("""은 는 이 가 을 를 의 에 에게 에게서 께 에서 에서는 에서의 에게는 으로 로 으로서 로서 으로써 로써 으로부터 로부터
와 과 및 도 만 까지 부터 마다 보다 처럼 이나 나 이라 라 이란 란 이라도 라도 에는 에도 으로는 로는 으로의 로의 과의 와의
과는 와는 은요 이며 며 이고 고 에의 만을 만이 까지의 부터의 에서도 이든지 든지""".split(), key=len, reverse=True)
VERBISH = re.compile(r"(하다|한다|하여|하는|하고|하며|하면|하지|할|한|된다|되어|되는|되고|된|될|있다|있는|없는|없이|"
                     r"이다|하여야|하거나|하였|받은|받는|받아|따른|따라|관한|대한|위한|위하여|의한|의하여|인한|으로써|같은|아니|"
                     r"하|되|있|없|도록|지|게|면|며|려|쳐|으려|면서|거나|더라도|다고|라고|하여는|하여서는)$")
TOKEN = re.compile(r"[가-힣A-Za-z0-9ㆍ·]+")
STOP = set("이 그 저 것 등 수 및 또는 각 호 조 항 목 제 경우 때 자 바 중 외 내 해당 다음 이하 이상 미만 초과 같다 한다 있다 없다 "
           "위 아래 전 후 따로 다른 모든 각각 그 밖의 이 법 법 령 어느 하나 밖에 이를 이에 자신 해당하는 때에는 정하는 중에서 사이에".split())
REFLIKE = re.compile(r"^(제\d|\d)")


def bare(tok: str) -> bool:
    """no particle-like ending at all (safe as a non-final word of a compound term)."""
    return not any(tok.endswith(j) for j in JOSA)


def tokens(text: str):
    """words in order; "" marks a break (comma, period, bracket) that a compound term must not cross."""
    out = []
    for seg in re.split(r"[,.;:()「」『』“”\"'\[\]<>]", text or ""):
        out += TOKEN.findall(seg) + [""]
    return out


VERB_STEM = re.compile(r"(하|되|다|있|없|않|지|게|려|으|시)$")   # "정하+는", "필요하다+고": a verb, not noun+particle


def analyse(counts: Counter, min_variety: int):
    """token → (stem, josa). Candidate stems are the token minus each particle. A candidate counts only if the
    stem takes ≥ min_variety distinct endings in the corpus ('' included) and does not end like a verb stem.
    The candidate with the most endings wins, ties go to the shorter stem ("때에는" → 때 + 에는, not 때에 + 는).
    No candidate → the token is kept whole ("100분의", "회의를" stays 회의 + 를 because 회 is not attested)."""
    endings: dict[str, set] = defaultdict(set)
    for tok in counts:
        endings[tok].add("")
        for j in JOSA:
            if tok.endswith(j) and len(tok) > len(j):
                endings[tok[: -len(j)]].add(j)
    out = {}
    for tok in counts:
        best = None
        for j in JOSA:
            if not tok.endswith(j) or len(tok) <= len(j):
                continue
            s = tok[: -len(j)]
            if VERB_STEM.search(s) or s.isdigit():
                continue
            v = len(endings[s])
            need = min_variety + (2 if len(s) == 1 else 0)   # one-syllable stems (때, 것, 자) need more evidence
            if len(s) == 1 and s not in counts:
                continue
            if v >= need and (best is None or v > best[2] or (v == best[2] and len(s) < len(best[0]))):
                best = (s, j, v)
        out[tok] = (best[0], best[1]) if best else (tok, "")
    return out, endings


def canon(term: str) -> str:
    return re.sub(r"[\sㆍ·]", "", term)


def edit1(a: str, b: str) -> bool:
    """Levenshtein distance exactly 1 (one substitution, insertion or deletion)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i + (len(a) == len(b)):] == b[i + 1:]


def bigrams(s: str) -> set:
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", action="append", default=[], help="법령 이름 또는 L-ID (여러 번). 없으면 법률·시행령 전부")
    ap.add_argument("--top", type=int, default=2000, help="클러스터링할 상위 용어 수")
    ap.add_argument("--min-freq", type=int, default=5)
    ap.add_argument("--min-variety", type=int, default=3,
                    help="조사를 떼려면 어간이 코퍼스에서 나타나는 서로 다른 끝(조사 없음 포함) 수의 최소값")
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    od = a.out / "terms"
    od.mkdir(parents=True, exist_ok=True)

    want = set()
    if a.law:
        for ln in (a.out / "laws.jsonl").open(encoding="utf-8"):
            r = json.loads(ln)
            names = {r.get("uid"), r.get("title"), r.get("title_norm")}
            if names & set(a.law) or (r.get("title_norm") in {re.sub(r"\s", "", x) for x in a.law}):
                want.add(r.get("uid"))
    counts: Counter = Counter()
    seqs = []                 # token sequences per article (for multi-word terms)
    laws_of: dict[str, set] = defaultdict(set)
    defined: dict[str, str] = {}
    rx_def = re.compile(r"[\"“]([^\"”]{1,40})[\"”]\s*(?:이)?란\s")
    rx_abbr = re.compile(r"이하[^\"“”]{0,20}[\"“]([^\"”]{1,30})[\"”]\s*(?:이)?라\s*한다")
    abbr: Counter = Counter()
    added: dict[str, str] = {}   # a paragraph's text may already contain its items: count each sentence once
    for ln in log.lines(a.out / "units.jsonl", desc="units"):
        u = json.loads(ln)
        law = u.get("law_uid", "")
        if not law.startswith("L") or (want and law not in want) or u.get("deleted"):
            continue
        text = u.get("text") or ""
        par = added.get(u.get("parent") or "", "")
        added[u["uid"]] = par if text and text in par else text
        if not text or text in par:
            continue
        for m in rx_abbr.finditer(text):
            abbr[m.group(1)] += 1
        for m in rx_def.finditer(text):
            defined.setdefault(canon(m.group(1)), u["uid"])
        ts = tokens(text)
        counts.update(x for x in ts if x)
        seqs.append((law, ts))
    log.say(1, f"조문 {len(seqs)}개, 서로 다른 어절 {len(counts)}개")

    ana, endings = analyse(counts, a.min_variety)
    with (od / "tokens.tsv").open("w", encoding="utf-8") as fh:
        fh.write("token\tcount\tstem\tjosa\tstem_endings\n")
        for tok, c in counts.most_common():
            s, j = ana[tok]
            fh.write(f"{tok}\t{c}\t{s}\t{j}\t{len(endings.get(s, ()))}\n")

    # term candidates: single stems + 2-3 word compounds whose non-final words carry no particle
    term_freq: Counter = Counter()
    surface: dict[str, Counter] = defaultdict(Counter)
    for law, ts in seqs:
        st = [ana[t] if t else ("", "") for t in ts]
        for i, (s, j) in enumerate(st):
            if len(s) >= 2 and s not in STOP and not VERBISH.search(s) and not REFLIKE.search(s):
                term_freq[s] += 1; laws_of[s].add(law); surface[canon(s)][s] += 1
            phrase, ok = s, (j == "" and bare(ts[i]) and len(s) >= 2 and not VERBISH.search(s)
                             and s not in STOP and not REFLIKE.search(s))
            for k in (1, 2):
                if not ok or i + k >= len(st):
                    break
                s2, j2 = st[i + k]
                if s2 in STOP or VERBISH.search(s2) or len(s2) < 2 or REFLIKE.search(s2):
                    break
                phrase = phrase + " " + s2
                term_freq[phrase] += 1; laws_of[phrase].add(law); surface[canon(phrase)][phrase] += 1
                ok = j2 == "" and bare(ts[i + k])
    # variant level: same canonical spelling
    var_freq: Counter = Counter()
    for t, c in term_freq.items():
        var_freq[canon(t)] += c
    top = [v for v, c in var_freq.most_common() if c >= a.min_freq][: a.top]
    name = {v: surface[v].most_common(1)[0][0] for v in top}

    # alias level (same term): equal after canon (spacing, ㆍ/·). Spelling similarity is NOT used: one syllable
    # is a morpheme in Korean (처리/관리, 고정형/이동형, 처리자/처리). Abbreviations the law itself declares
    # ("(이하 "X"라 한다)") are listed separately.
    # Head level (hypernym candidates): a longer term ending with a shorter one (금융위원회 → 위원회) is listed
    # under that head but NOT merged: distinct entities stay distinct.
    parent = {v: v for v in top}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x

    alias = defaultdict(list)
    for v in top:
        alias[find(v)].append(v)
    head_of: dict[str, str] = {}
    under: dict[str, list] = defaultdict(list)
    tops = set(top)
    for v in top:
        for k in range(1, len(v) - 1):       # longest proper suffix that is itself a frequent term
            h = v[k:]
            if len(h) >= 2 and h in tops:
                head_of[v] = h
                under[h].append(v)
                break

    with (od / "terms.tsv").open("w", encoding="utf-8") as fh:
        fh.write("term\tfreq\tn_laws\tvariants\talias_of\thead\tdefined_in\n")
        for v in top:
            vs = ",".join(s for s, _ in surface[v].most_common(5))
            nl = len(set().union(*(laws_of[s] for s in surface[v])))
            fh.write(f"{name[v]}\t{var_freq[v]}\t{nl}\t{vs}\t{name[find(v)] if find(v) != v else ''}\t"
                     f"{name[head_of[v]] if v in head_of else ''}\t{defined.get(v, '')}\n")
    md = [f"# 용어 클러스터 ({len(seqs)} 조문, 상위 {len(top)} 용어)", "",
          "## 같은 용어 (표기 차이·거의 같은 철자)", "", "| 대표 | 합계 빈도 | 묶인 표기 |", "|---|---|---|"]
    for root, vs in sorted(alias.items(), key=lambda kv: -sum(var_freq[v] for v in kv[1])):
        forms = [s for v in vs for s, _ in surface[v].most_common(4)]
        if len(forms) < 2:
            continue
        md.append(f"| {name[root]} | {sum(var_freq[v] for v in vs)} | " + ", ".join(forms[:10]) + " |")
    md += ["", "## 법이 정한 약칭 (이하 \"X\"라 한다) — 같은 용어의 근거", "",
           ", ".join(f"{k} ({c})" for k, c in abbr.most_common(80))]
    md += ["", "## 상위어 후보 (같은 끝말: 묶지 않고 나열만)", "", "| 끝말 (상위어 후보) | 빈도 | 더 구체적인 용어 (빈도) |", "|---|---|---|"]
    for h, vs in sorted(under.items(), key=lambda kv: -len(kv[1]))[:200]:
        vs.sort(key=lambda v: -var_freq[v])
        md.append(f"| {name[h]} | {var_freq[h]} | " + ", ".join(f"{name[v]} ({var_freq[v]})" for v in vs[:12])
                  + (" …" if len(vs) > 12 else "") + " |")
    md += ["", "## 조사 판단 점검 (같은 글자가 조사일 때와 아닐 때)", "",
           "| 어절 | 빈도 | 판단 | 어간의 서로 다른 끝 수 |", "|---|---|---|---|"]
    shown = 0
    for tok, c in counts.most_common():
        s, j = ana[tok]
        if any(tok.endswith(x) and len(tok) - len(x) >= 2 for x in JOSA):
            md.append(f"| {tok} | {c} | {s + ' + ' + j if j else '통째로 (조사 아님)'} | {len(endings.get(s, ()))} |")
            shown += 1
            if shown >= 60:
                break
    (od / "clusters.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log.say(1, f"→ {od}/terms.tsv, clusters.md, tokens.tsv")


if __name__ == "__main__":
    main()
