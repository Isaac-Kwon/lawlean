# SPDX-License-Identifier: Apache-2.0
"""PA6: boilerplate clusters (word shingles + seeded MinHash) and their deviants; 양벌규정 without the due-care proviso.

Units: leaf units (no child units) whose normalized text has at least MIN_CHARS characters. Normalization: citation wording and
「law names」 become § (style.scrub), digits become 0, names of bodies and offices (…위원회, …장관, …청장 ...) become <기관>, citation ranges (제N조부터 제M조까지, 제N조ㆍ제M조, 제N조 내지 제M조) become one §, middle dots, commas, quotes and brackets become spaces, runs of white space collapse. The raw unit text is kept in the output (`raw_text`, `raw_majority`); a difference that is only spacing inside a span is not a deviation. Identical normalized texts are one *form*. A form keeps its numbers (only the signature used for clustering reads every digit as 0), so a deviant whose only difference is a number (5년 vs 2년, 100분의 15 vs 3분의 1) is listed with `numeric_change=1` and the numbers in `diff`: a review candidate of its own.
Shingles are SHINGLE=3 consecutive tokens; MinHash has PERMS=64 seeded universal hashes over crc32 of the shingle (no Python hash(),
so a run is deterministic). Forms whose signatures agree in BANDS=16 bands of ROWS=4 are candidate pairs; a pair is joined when
the signature agreement (an estimate of the Jaccard similarity of the shingle sets) is at least JOIN. Joined forms are one cluster
(union-find). A cluster counts as boilerplate when its units come from at least MIN_LAWS laws. Its *majority form* is the form used by
the most laws. Fill-in slots are learned per cluster: a span of the majority form that at least SLOT_MIN distinct forms fill differently is a slot, and
differences inside slots do not count. A form is a deviant only when it differs from the majority outside the slots (column `diff`); forms that differ only in
slots are counted as `fill_in_only_units`.
A band bucket larger than BUCKET_CAP is compared through its first BUCKET_CAP members only (stated in stats.json as `capped_buckets`).

양벌규정: an article whose text holds "행위자를 벌하는 외에" and a fine word (벌금/과료/과태료). It is a deviant when the same article lacks
the due-care exemption (any "<adjective> 주의와 감독을"; the adjective is kept as `exemption_form`: 상당한, 적절한, 정당한 ...). Review candidates only: the Constitutional Court has held such provisions
without an exemption unconstitutional in a number of decisions, but the decision numbers are not verified here: the pinned corpus
holds no annotation tying a decision to a 양벌규정 (cc_decisions has none), so none is cited.
"""
from __future__ import annotations

import difflib
import re
import random
import zlib
from collections import Counter, defaultdict

import numpy as np

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of
from .style import scrub

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
MIN_CHARS = 40
SHINGLE = 3
PERMS = 64
BANDS, ROWS = 16, 4
JOIN = 0.75
MIN_LAWS = 5
BUCKET_CAP = 40
MAXH = (1 << 31) - 1
RE_DIGIT = re.compile(r"\d+")
RE_SPACE = re.compile(r"\s+")
RE_ORG_LIST = re.compile(r"<기관>(?:\s*(?:및|또는|,|ㆍ|·)?\s*<기관>)+")   # an enumeration of organs, ministers or office-holders is one slot
PARTICLE = "은|는|이|가|을|를|의|에게|에서|에|와|과|으로|로|도|만|께|이나|나|이며|이고"
RE_ORG = re.compile(r"[가-힣ㆍ]*(?:위원회|위원장|협의회|심의회|조정회|장관|청장|처장|교육감|도지사|구청장|군수|시장|공단|공사|센터|부위원장|이사장|사장|회장|부회장|의장|부의장|총장|대표이사|차관|차장|원장|본부장|국장|실장|연구원|진흥원|평가원)(?:등)?"
                    rf"(?:{PARTICLE})?(?![가-힣])")   # a word of its own: not 공사기간, 군수품
SLOT_MIN = 3
RE_RANGE = re.compile(r"§\s*(?:부터|내지|ㆍ|·|,|및|또는|와|과|이나|나)?\s*§(?:\s*까지)?|§\s*까지")   # 제N조부터 제M조까지 / 제N조ㆍ제M조 / 제N조 내지 제M조
RE_PUNCT = re.compile(r"[ㆍ·,;:\"'“”‘’「」『』()\[\]]")
RE_YB = re.compile(r"행위자(?:를|도)?\s*(?:처)?벌하는\s*(?:것\s*)?외에")
RE_FINE = re.compile(r"벌금|과료|과태료")
RE_EXEMPT = re.compile(r"(?:(?P<adj>[가-힣]+)\s+)?주의와\s*감독을")


def normalize(text: str, numbers: bool = True) -> str:
    """Law names and article numbers (§), numbers and amounts (0; only with numbers=True, the default used for clustering), and names of bodies and offices (<기관>) become placeholders;
    citation ranges (부터/까지, 내지, ㆍ, 및 between two §) become one §; middle dots, commas, quotes and brackets become spaces."""
    t = scrub(text)
    t = RE_ORG.sub("<기관>", RE_DIGIT.sub("0", t) if numbers else t)   # an organ or body name is a slot filler; its particle goes with it
    prev = None
    while prev != t:                      # a list of three citations needs two passes
        prev, t = t, RE_RANGE.sub("§", t)
    t = re.sub(r"§의\s*규정", "§", t)
    t = RE_SPACE.sub(" ", RE_PUNCT.sub(" ", t)).strip()
    return RE_ORG_LIST.sub("<기관>", t)


RE_TRAIL = re.compile(rf"(?:{PARTICLE})$")


def bare(tok: str) -> str:
    """A token without a closing full stop and one trailing particle (은/는/이/가/을/를/의/에게/에서 ...): particle-only differences are benign."""
    t = tok.rstrip(".")
    s = RE_TRAIL.sub("", t)
    return s if len(s) >= 2 or s in ("§", "<기관>") else t


def slot_spans(major: list[str], others: list[list[str]]) -> set[tuple[int, int]]:
    """Spans (i1, i2) of the majority tokens that at least SLOT_MIN distinct forms fill differently: fill-in slots learned from the cluster."""
    fill: dict[tuple[int, int], set[str]] = defaultdict(set)
    for o in others:
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, major, o, autojunk=False).get_opcodes():
            if tag != "equal":
                fill[(i1, i2)].add(" ".join(o[j1:j2]))
    return {sp for sp, v in fill.items() if len(v) >= SLOT_MIN}


def real_diff(major: list[str], form: list[str], slots: set[tuple[int, int]]) -> list[str]:
    """Differences of `form` from the majority outside the fill-in slots, as 'majority tokens -> form tokens'."""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, major, form, autojunk=False).get_opcodes():
        if tag != "equal" and (i1, i2) not in slots and "".join(map(bare, major[i1:i2])) != "".join(map(bare, form[j1:j2])):   # spacing or a particle only: not a difference
            out.append(f"{' '.join(major[i1:i2])} -> {' '.join(form[j1:j2])}")
    return out


# nouns that name whom a rule addresses: swapping one for another is a change of the target group, not of the rule
TARGET_GROUP = ("근로자", "사용자", "사업주", "사업자", "국민", "주민", "학생", "환자", "소비자", "수급자", "신청인", "청구인", "피해자", "대상자",
                "이용자", "종사자", "공무원", "직원", "임직원", "조합원", "회원", "입주자", "납세자", "납세의무자", "의무자", "외국인", "영업자", "보험자",
                "피보험자", "가입자", "당사자", "관계인", "선원", "어업인", "농업인", "농어업인", "군인", "교원", "아동", "청소년", "노인", "장애인")
_TG = "|".join(sorted(TARGET_GROUP, key=len, reverse=True))
RE_TG = re.compile(rf"(?:{_TG})")
ORGAN_TOK = re.compile(r"^(?:<기관>|[가-힣ㆍ]*(?:위원회|협의회|심의회|공단|공사|센터|연구원|진흥원|평가원|위원장|장관|청장|처장|원장|이사장|회장|총장|조합|협회|은행|재단|학교|법원|경찰서|사무소|관리소))$")


def change_kind(diff: list[str]) -> str:
    """Classify the differences of a deviant: "organ_only" when every changed span swaps one organ or office name for another,
    "target_group_only" when every changed span swaps one target-group noun for another (조사 ignored), else "real".
    A review candidate either way: the classes only set the likely benign changes apart from the others."""
    if not diff:
        return "real"
    kinds = set()
    for d in diff:
        a, _, b = d.partition(" -> ")
        ta, tb = [bare(x) for x in a.split()], [bare(x) for x in b.split()]
        if ta and tb and all(ORGAN_TOK.match(x) for x in ta + tb):
            kinds.add("organ_only")
        elif ta and tb and all(RE_TG.fullmatch(RE_TRAIL.sub("", x)) or RE_TG.fullmatch(x) for x in ta + tb):
            kinds.add("target_group_only")
        else:
            return "real"
    return kinds.pop() if len(kinds) == 1 else "real"


def exemption_form(text: str) -> str:
    m = RE_EXEMPT.search(text)
    if not m:
        return ""
    return m.group("adj") if m.group("adj") and m.group("adj") not in ("관하여", "업무에") else "(none)"


def shingles(norm: str) -> list[int]:
    t = norm.split(" ")
    grams = [" ".join(t[i:i + SHINGLE]) for i in range(max(1, len(t) - SHINGLE + 1))]
    return sorted({zlib.crc32(g.encode("utf-8")) % MAXH for g in grams})


def hashes(seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = random.Random(seed)
    return (np.array([rng.randrange(1, MAXH) for _ in range(PERMS)], dtype=np.uint64),
            np.array([rng.randrange(0, MAXH) for _ in range(PERMS)], dtype=np.uint64))


def signature(sh: list[int], a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x = np.array(sh, dtype=np.uint64)[:, None]
    return ((x * a[None, :] + b[None, :]) % np.uint64(MAXH)).min(axis=0).astype(np.uint32)


def similarity(s1: np.ndarray, s2: np.ndarray) -> float:
    return float((s1 == s2).mean())


def band_keys(sigs: np.ndarray) -> list[np.ndarray]:
    mult = [np.uint64(1000003), np.uint64(998244353), np.uint64(1000000007), np.uint64(1)]
    out = []
    for k in range(BANDS):
        blk = sigs[:, k * ROWS:(k + 1) * ROWS].astype(np.uint64)
        key = np.zeros(len(sigs), dtype=np.uint64)
        for j in range(ROWS):
            key = key * mult[j] + blk[:, j] + np.uint64(k)
        out.append(key)
    return out


class UnionFind:
    def __init__(self, n: int) -> None:
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def cluster_forms(sigs: np.ndarray) -> tuple[UnionFind, int, int]:
    """Union forms whose signature agreement is at least JOIN; returns (uf, pairs_joined, capped_buckets)."""
    uf = UnionFind(len(sigs))
    joined = capped = 0
    for key in band_keys(sigs):
        order = np.argsort(key, kind="stable")
        ks = key[order]
        cuts = np.flatnonzero(np.diff(ks)) + 1
        for grp in np.split(order, cuts):
            if len(grp) < 2:
                continue
            if len(grp) > BUCKET_CAP:
                capped += 1
                anchors = grp[:BUCKET_CAP]
            else:
                anchors = grp
            for i in grp:
                for j in anchors:
                    if j >= i and len(grp) <= BUCKET_CAP:
                        continue
                    if j == i or uf.find(int(i)) == uf.find(int(j)):
                        continue
                    if similarity(sigs[i], sigs[j]) >= JOIN:
                        uf.union(int(i), int(j))
                        joined += 1
    return uf, joined, capped


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    a, b = hashes(ctx.seed)
    form_of: dict[str, int] = {}
    forms: list[str] = []
    members: list[list[str]] = []
    raw: list[str] = []
    art_text: dict[str, list[str]] = defaultdict(list)
    n = 0
    cur, buf, flag = None, [], False
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        t = u.get("text") or ""
        if u.get("deleted") or not t or law_of(u["uid"]) not in laws:
            continue
        art = article_of(u["uid"])
        if art != cur:
            if buf and flag:
                art_text[cur] = buf
            cur, buf, flag = art, [], False
        buf.append(t)
        flag = flag or bool(RE_YB.search(t))
        if u.get("n_children"):
            continue
        norm = normalize(t, numbers=False)
        if len(norm) < MIN_CHARS:
            continue
        i = form_of.get(norm)
        if i is None:
            i = form_of[norm] = len(forms)
            forms.append(norm)
            raw.append(t)
            members.append([])
        members[i].append(u["uid"])
    if buf and flag:
        art_text[cur] = buf
    ctx.progress("signatures", 0, len(forms))
    sigs = np.zeros((len(forms), PERMS), dtype=np.uint32)
    for i, f in enumerate(forms):
        sigs[i] = signature(shingles(RE_DIGIT.sub("0", f)), a, b)
        if i % common.PROGRESS_EVERY == 0:
            ctx.progress("signatures", i, len(forms), item=f[:60])
    ctx.progress("clustering", 0, len(forms))
    uf, joined, capped = cluster_forms(sigs)
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(forms)):
        groups[uf.find(i)].append(i)
    clusters, devs = [], []
    unit_law = {}
    cid = 0
    for root in sorted(groups):
        fs = groups[root]
        by_law = {f: {law_of(u) for u in members[f]} for f in fs}
        laws_all = set().union(*by_law.values())
        if len(laws_all) < MIN_LAWS or len(fs) < 2:
            continue
        cid += 1
        major = max(fs, key=lambda f: (len(by_law[f]), len(members[f]), -f))
        cl = f"C{cid:05d}"
        clusters.append({"cluster": cl, "n_forms": len(fs), "n_units": sum(len(members[f]) for f in fs), "n_laws": len(laws_all),
                         "majority_laws": len(by_law[major]), "majority_share": round(len(by_law[major]) / len(laws_all), 3),
                         "majority_form": forms[major][:200]})
        mt = forms[major].split(" ")
        mt0 = [RE_DIGIT.sub("0", x) for x in mt]
        slots = slot_spans(mt, [forms[f].split(" ") for f in fs if f != major])
        fill_only = 0
        for f in fs:
            if f == major:
                continue
            ft = forms[f].split(" ")
            diff = real_diff(mt, ft, slots)
            numeric = int(bool(diff) and not real_diff(mt0, [RE_DIGIT.sub("0", x) for x in ft], slots))   # only the numbers differ
            if not diff:
                fill_only += len(members[f])
                continue
            for uid in members[f]:
                lw = laws[law_of(uid)]
                devs.append({"key": uid, "cluster": cl, "uid": uid, "law": lw["uid"], "title": lw["title"], "ministry": lw["ministry"],
                             "force": lw["force"], "similarity": round(similarity(sigs[f], sigs[major]), 3),
                             "form_laws": len(by_law[f]), "numeric_change": numeric, "change_kind": change_kind(diff), "diff": " | ".join(diff)[:300], "text": forms[f][:300], "majority_form": forms[major][:300],
                             "raw_text": raw[f], "raw_majority": raw[major]})
        clusters[-1]["slots"] = len(slots)
        clusters[-1]["fill_in_only_units"] = fill_only
    common.write_tsv(life.out("clusters.tsv"), ["cluster", "n_forms", "n_units", "n_laws", "majority_laws", "majority_share", "majority_form", "slots", "fill_in_only_units"], clusters)
    dcols = ["cluster", "uid", "law", "title", "ministry", "force", "similarity", "form_laws", "numeric_change", "change_kind", "diff", "text", "majority_form", "raw_text", "raw_majority"]
    common.write_tsv(life.out("deviants.tsv"), dcols, devs)

    yb = []
    for art in sorted(art_text):
        text = " ".join(art_text[art])
        if not (RE_YB.search(text) and RE_FINE.search(text)):
            continue
        lw = laws[law_of(art)]
        yb.append({"key": art, "article": art, "law": lw["uid"], "title": lw["title"], "ministry": lw["ministry"], "force": lw["force"],
                   "exemption": int(bool(RE_EXEMPT.search(text))),
                   "exemption_form": exemption_form(text), "text": RE_SPACE.sub(" ", text)[:300]})
    ybd = [r for r in yb if not r["exemption"]]
    common.write_tsv(life.out("yangbeol.tsv"), ["article", "law", "title", "ministry", "force", "exemption", "exemption_form", "text"], yb)
    common.write_tsv(life.out("yangbeol_deviants.tsv"), ["article", "law", "title", "ministry", "force", "text"], ybd)

    bylaw = defaultdict(Counter)
    for r in devs:
        bylaw[r["law"]]["deviant_units"] += 1
    for r in yb:
        bylaw[r["law"]]["yangbeol_articles"] += 1
        bylaw[r["law"]]["yangbeol_without_exemption"] += 1 - r["exemption"]
    lrows = [{"uid": u, "title": laws[u]["title"], "kind": laws[u]["kind"], "ministry": laws[u]["ministry"], "force": laws[u]["force"],
              **{k: c.get(k, 0) for k in ("deviant_units", "yangbeol_articles", "yangbeol_without_exemption")}} for u, c in sorted(bylaw.items())]
    common.write_tsv(life.out("law_metrics.boilerplate.tsv"), ["uid", "title", "kind", "ministry", "force", "deviant_units", "yangbeol_articles",
                                                               "yangbeol_without_exemption"], lrows)
    samples = []
    real_devs = [r for r in devs if r["change_kind"] == "real"]       # organ-only and target-group-only changes are listed apart, not sampled
    for g, pool in (("deviant", real_devs), ("yangbeol_deviant", ybd)):
        samples += common.merge_judgements(common.sample_rows(pool, "key", ctx.seed), ctx.judged, g)
    common.write_tsv(life.out("samples.tsv"), ["group", "key", "cluster", "law", "title", "force", "similarity", "numeric_change", "diff", "text", "majority_form", "raw_text", "raw_majority", "verdict", "reason"],
                     samples)
    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "params": {"min_chars": MIN_CHARS, "shingle": SHINGLE, "perms": PERMS, "bands": BANDS,
             "rows": ROWS, "join": JOIN, "min_laws": MIN_LAWS, "bucket_cap": BUCKET_CAP},
             "leaf_units": sum(len(m) for m in members), "forms": len(forms), "pairs_joined": joined, "capped_buckets": capped,
             "clusters": len(clusters), "deviant_units": len(devs), "deviants_by_change_kind": dict(Counter(r["change_kind"] for r in devs)), "fill_in_only_units": sum(c["fill_in_only_units"] for c in clusters), "numeric_change_units": sum(r["numeric_change"] for r in devs),
             "deviants_by_force": {f: sum(1 for r in devs if r["force"] == f) for f in (IN_FORCE, LATER)},
             "cluster_laws": common.describe([c["n_laws"] for c in clusters]),
             "yangbeol_articles": len(yb), "yangbeol_without_exemption": len(ybd),
             "exemption_forms": dict(Counter(r["exemption_form"] for r in yb if r["exemption"]).most_common(12)),
             "yangbeol_by_force": {f: {"articles": sum(1 for r in yb if r["force"] == f),
                                       "without_exemption": sum(1 for r in ybd if r["force"] == f)} for f in (IN_FORCE, LATER)},
             "constitutional_court": "decision numbers not verified; the pinned corpus holds no annotation tying a decision to a 양벌규정",
             "judged": common.judged_counts(samples)}
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"clusters": len(clusters), "deviant_units": len(devs), "fill_in_only_units": sum(c["fill_in_only_units"] for c in clusters), "numeric_change_units": sum(r["numeric_change"] for r in devs), "yangbeol_articles": len(yb), "yangbeol_without_exemption": len(ybd)}
    return stats
