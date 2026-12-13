#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Type every frequent term by combining rule-based signals, like fitting puzzle pieces (Isaac, 2026-12-10).

Each rule casts weighted votes for a type; the type with the most weight wins, and the margin is the
confidence. What stays generic (사항, 조치, 내용 …) or has no clear winner goes to llm_residual.tsv.
여러 기계적 규칙(접미사, 조사 역할, 정의문, 약칭, 부처·법령 목록, 수식어 떼기)이 각자 표를 던지고 합쳐서 유형을 정한다.

Types: action (a noun that names an action in lawlean/nlp/actions.py FAMILIES: 동의, 처리, 제공 …), person, agency, document, money, law, right, facility, info, proceeding, period, act, place, generic,
       function (다만, 각 호 …), verb_form (알려야 …: a josa/ending split error upstream)
Signals (weight):
  suffix      head-noun suffix: ~자/인/관/장/원(위원·직원) person; ~청/부/처/위원회/공단/기관/법원 agency;
              ~서/대장/명부/증/기록/파일 document; ~금/료/세/비용 money; ~법/령/규칙/조례/고시 law; ~권 right; …   (2)
  role        how the term is used in decomposed clauses (out/decomp/clauses.jsonl): actor (은/는/이/가) or
              recipient (에게) → person|agency; target (을/를) → not an agent                                    (1 per 5 uses, ≤3)
  definition  "X란 … N을 말한다": the type of the defining head noun N; "… 자를 말한다" → person                   (3)
  alias       "(이하 X라 한다)": the type of the phrase it abbreviates                                         (2)
  ministry    exact match to a ministry name in laws.jsonl → agency                                           (4)
  law_title   exact match to a law title (or 「X」 in text) → law                                              (4)
  hypernym    strip 관계/소속/관할/해당/그 밖의/다른/각 → the rest's type                                         (1)
  numbers     the clause slot detectors (deadline/threshold) already cover quantities; terms made of digits → period/money

  python3 scripts/11_term_types.py --out out            # after 08_term_clusters.py and 10_decompose.py
Writes out/terms/term_types.tsv, types.md, llm_residual.tsv.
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
from lawlean.nlp.actions import FAMILIES  # noqa: E402

ACTION_NOUNS = {m for mem in FAMILIES.values() for m in mem if not m.endswith("다") and " " not in m}

SUFFIX = [  # (regex on the term, type); first match wins, longer endings first
    (r"(위원회|공단|공사|진흥원|연구원|법원|기관|청|처|센터|협회|조합|본부|사무소|지방자치단체|국가|정부|단체|법인|회사|부)$", "agency"),
    (r"(처리자|사업자|당사자|대리인|관리자|책임자|위원장|위원|직원|공무원|장관|청장|시장|군수|구청장|지사|사람|개인|주체|자|인|관|장)$", "person"),
    (r"(인증|승인|허가|인가|등록|지정|신고|절차|심의|의결|조정|소송|재판|처분|심판|조사|감사|분쟁)$", "proceeding"),
    (r"(정보|자료|데이터|기술)$", "info"),
    (r"(신청서|보고서|계획서|확인서|증명서|서류|대장|명부|증|기록|파일|문서|장부|목록|계획|처리방침|서식)$", "document"),
    (r"(과징금|과태료|벌금|수수료|보조금|부담금|이행강제금|비용|금액|금|료|세)$", "money"),
    (r"(법률|법령|법|대통령령|총리령|부령|시행령|시행규칙|규칙|조례|고시|훈령|예규|규정)$", "law"),
    (r"(권리|권한|권)$", "right"),
    (r"(시설|장치|기기|설비|시스템|망)$", "facility"),
    (r"(기간|기한|연도|시기|일)$", "period"),
    (r"(행위|사고|침해|유출|위반)$", "act"),
    (r"(구역|지역|장소|국외|국내)$", "place"),
]
GENERIC = {"사항", "조치", "내용", "방법", "기준", "것", "경우", "범위", "목적", "사유", "결과", "업무", "사무", "현황", "등",
           "필요", "관련", "대상", "요건", "형태", "정도", "여부", "수준", "관계", "때", "바"}
FUNCTION = {"다만", "호의", "각", "그", "이", "해당", "또는", "및", "같은", "다음", "이하", "이상", "미만", "초과", "제외"}
MODIFIERS = re.compile(r"^(관계|소속|관할|해당|그 밖의|다른|각|소관|관련|담당)\s*")
AGENT = {"person", "agency"}


def suffix_type(t: str) -> str:
    for rx, ty in SUFFIX:
        if re.search(rx, t.replace(" ", "")):
            return ty
    return ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--min-margin", type=float, default=0.6, help="winner share below this → llm_residual")
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    td = a.out / "terms"
    rows = []
    with (td / "terms.tsv").open(encoding="utf-8") as fh:
        head = fh.readline().rstrip("\n").split("\t")
        for ln in fh:
            rows.append(dict(zip(head, ln.rstrip("\n").split("\t"))))
    terms = {r["term"]: r for r in rows}

    ministries, titles = set(), set()
    for ln in (a.out / "laws.jsonl").open(encoding="utf-8"):
        r = json.loads(ln)
        ministries.update(m.replace(" ", "") for m in r.get("ministries") or [])
        titles.add(r.get("title_norm") or "")

    votes: dict[str, Counter] = defaultdict(Counter)
    why: dict[str, list] = defaultdict(list)

    def vote(t, ty, w, ev):
        if t in terms and ty:
            votes[t][ty] += w
            why[t].append(f"{ev}:{ty}")

    for t in terms:
        tn = t.replace(" ", "")
        if t in FUNCTION:
            vote(t, "function", 5, "function")
        if t in GENERIC:
            vote(t, "generic", 3, "generic")
        if re.search(r"(야|여|으로|에서|하고|하며|하는|한다|된다|할|될)$", t) and not suffix_type(t):
            vote(t, "verb_form", 3, "ending")
        last = t.split(" ")[-1]
        if t in ACTION_NOUNS or (" " in t and last in ACTION_NOUNS):
            vote(t, "action", 3, "action_noun")
        st = suffix_type(t)
        if st and t not in GENERIC:
            vote(t, st, 2, "suffix")
        if tn in ministries:
            vote(t, "agency", 4, "ministry")
        if tn in titles:
            vote(t, "law", 4, "law_title")
        m = MODIFIERS.match(t)
        if m and t[m.end():] and suffix_type(t[m.end():]):
            vote(t, suffix_type(t[m.end():]), 1, "hypernym")

    # roles from decomposed clauses, plus definitions / aliases
    role = defaultdict(Counter)
    dec = a.out / "decomp" / "clauses.jsonl"
    if dec.exists():
        def last_noun(v: str) -> str:
            v = re.sub(r"\s*\([^()]*\)", "", v).strip()
            v = re.sub(r"(은|는|이|가|을|를|에게|에게는|의)$", "", v)
            if v in terms:
                return v
            w = v.split(" ")
            for k in range(min(3, len(w)), 0, -1):
                if " ".join(w[-k:]) in terms:
                    return " ".join(w[-k:])
            return ""
        for ln in log.lines(dec, desc="clauses"):
            c = json.loads(ln)
            f = c.get("frame", {})
            # agent evidence only from active clauses (not passive 되다, delegation "…은 대통령령으로 정한다", definitions)
            passive = c.get("lemma", "").endswith("되다") or f.get("delegation") or f.get("definition") or f.get("alias") and False
            acts = None if passive else f.get("actor")
            for v in (acts if isinstance(acts, list) else [acts] if acts else []):
                n = last_noun(v)
                if n:
                    role[n]["actor"] += 1
            for k in ("recipient", "target", "means"):
                for v in f.get(k) or []:
                    n = last_noun(v)
                    if n:
                        role[n][k] += 1
            if f.get("definition"):
                d = f["definition"].strip("“”\" ")
                m = re.search(r"([가-힣]+)(?:을|를)\s*말한다", c["text"])
                if d in terms and m:
                    hd = m.group(1)
                    ty = "person" if hd in ("자", "사람", "개인", "법인") else suffix_type(hd)
                    vote(d, ty, 3, "definition")
            if f.get("alias"):
                al = f["alias"].strip("“”\" ")
                src = c["text"].split("(이하")[0].split(" ")[-1] if "(이하" in c["text"] else ""
                vote(al, suffix_type(src), 2, "alias")
    for t, rc in role.items():
        ag = rc["actor"] + rc["recipient"]
        if ag:
            w = min(3, 1 + ag // 5)
            st = suffix_type(t)
            vote(t, st if st in AGENT else "person|agency", w, f"role_agent{ag}")
        if rc["target"] >= 3 and not ag:
            vote(t, "thing", 1, f"role_target{rc['target']}")

    out, resid = [], []
    for t, r in terms.items():
        v = votes.get(t, Counter())
        if "person|agency" in v:      # resolve the role vote with the suffix vote if any
            w = v.pop("person|agency")
            best_agent = max((x for x in AGENT if v[x]), key=lambda x: v[x], default="person")
            v[best_agent] += w
        if "thing" in v and len(v) > 1:
            v.pop("thing")
        tot = sum(v.values())
        ty, w = (v.most_common(1)[0] if v else ("", 0))
        conf = w / tot if tot else 0.0
        out.append((t, r.get("freq", ""), ty, conf, v, why.get(t, []), role.get(t, Counter())))
        if not ty or ty in ("generic", "thing") or conf < a.min_margin:
            resid.append((t, r.get("freq", ""), ty, conf))
    with (td / "term_types.tsv").open("w", encoding="utf-8") as fh:
        fh.write("term\tfreq\ttype\tconfidence\tvotes\tevidence\troles\n")
        for t, fq, ty, conf, v, ev, rc in out:
            fh.write(f"{t}\t{fq}\t{ty}\t{conf:.2f}\t" + ",".join(f"{k}:{x}" for k, x in v.most_common()) + "\t"
                     + ",".join(ev[:6]) + "\t" + ",".join(f"{k}:{x}" for k, x in rc.most_common()) + "\n")
    with (td / "llm_residual.tsv").open("w", encoding="utf-8") as fh:
        fh.write("term\tfreq\tbest_guess\tconfidence\n")
        for t, fq, ty, conf in resid:
            fh.write(f"{t}\t{fq}\t{ty}\t{conf:.2f}\n")
    by = Counter(o[2] or "(none)" for o in out)
    md = [f"# 용어 유형 (규칙 투표, {len(out)} 용어)", "",
          f"- 규칙으로 정해진 비율: {(len(out) - len(resid)) / max(1, len(out)):.1%}  (나머지 {len(resid)}개 → llm_residual.tsv)",
          "", "| 유형 | 용어 수 | 예 |", "|---|---|---|"]
    for ty, n in by.most_common():
        ex = [o[0] for o in out if (o[2] or "(none)") == ty][:8]
        md.append(f"| {ty} | {n} | {', '.join(ex)} |")
    (td / "types.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log.say(1, f"용어 {len(out)}, 규칙 확정 {len(out) - len(resid)}, LLM 몫 {len(resid)} → {td}/types.md")


if __name__ == "__main__":
    main()
