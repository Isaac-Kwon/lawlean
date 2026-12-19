# SPDX-License-Identifier: Apache-2.0
"""E4: official interpretations as candidate test cases for the formalised laws.

An interpretation is a real question about a provision with an official answer. For the target laws (the PIPA bundle and the
pilot laws) every interpretation that cites a provision of them becomes one candidate case: the facts and the question as asked,
the official answer and its reasons, the provisions cited (in the question and in the answer), and a lexical class of the
answer (yes / no / mixed / several questions / unclear). Nothing is turned into Lean here: a person reads each case first, and
lane L decides which ones become must-pass or must-fail cases."""
from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.interp import index as e1
from lawlean.interp import sources
from lawlean.interp.bai import tail_of
from lawlean.interp.graph import Graph, article_of
from lawlean.platform import view

from . import inputs
from .job import IJob, jsonl, ymd

STAGE = "official_interp_cases"
TARGETS = Path(__file__).with_name("targets.json")
SAMPLE_PER_CLASS = 30
FIELD_CAP = {"facts": 1200, "question": 800, "answer": 1500, "reason": 1500}
RE_SENT = re.compile(r"(?<=[.?다요까])\s+|\n+")
RE_ASKS = re.compile(r"여부|인지|하는지|있는지|되는지|는지|가요|입니까|ㅂ니까|\?|어떻게|무엇|어느|어떤")
RE_ANON = re.compile(r"○○|OO|◯◯|[가-힣]{1,2}(?:시|군|구)\s*[○◯]")
USE = {"yes": "must_pass", "no": "must_fail", "mixed": "", "multi": "", "unclear": ""}
CLASSES = {
    "yes": ("the closing sentences of the answer allow the act, say the provision applies or that the duty exists",
            "회답 끝부분이 허용하거나 적용·의무가 있다고 함"),
    "no": ("the closing sentences do not allow it or say it does not apply", "회답 끝부분이 허용하지 않거나 적용되지 않는다고 함"),
    "mixed": ("both kinds of wording in the closing sentences", "허용·불허 표현이 함께 있음"),
    "multi": ("the answer replies to several numbered questions (질의 가, 나 ...): a person has to split it", "여러 질의(가, 나 ...)에 나누어 답함"),
    "unclear": ("neither kind of wording, or no answer text", "허용·불허 표현이 없거나 회답 본문이 없음"),
}
# A negative wording is looked for first and removed; the affirmative wording is looked for in what is left, so that
# "할 수 있는 것은 아닙니다" counts once, as a no.
NEG = re.compile(r"(?:할\s*)?수\s*있는\s*(?:것|바)(?:은|이)\s*아(?:니|닙)|수\s*없|불가|않(?:습니다|는다|다고|아야|으며|는|을|음|은|았|게)|아니(?:합니다|한다|라고|하다|하여|함)|아닌\s*것|어렵"
                 r"|아닙니다|아니라|해당(?:하|되)지|허용되지|못합니다|없습니다|없다고|없음|아님|필요(?:가|는)?\s*없")
POS = re.compile(r"할\s*수\s*있|가능|해당(?:합니다|한다|됩니다|된다|하는|함)|적용(?:됩니다|된다|할|함)|허용(?:됩니다|된다)|인정(?:됩니다|된다)"
                 r"|(?:하여야|해야|하여야만)\s*(?:합니다|한다|함)|필요(?:합니다|하다|함)|수\s*있(?:습니다|다|음)")
WEAK = re.compile(r"타당|무방|적정")        # agreement with what was just said: affirmative only when nothing negative is said
RE_MULTI = re.compile(r"질의\s*[가-하]\s*(?:에\s*대하여|에\s*대해|에\s*대한)|(?:^|\s)[가나다]\.\s*질의|(?:^|\s)[1-9]\.\s*질의")


def classify(answer: str) -> str:
    """Class of an answer (회답) by the wording of its last two sentences: yes, no, mixed, unclear; multi when it replies to
    several numbered questions. Lexical only: the polarity of the question decides what yes and no mean."""
    text = str(answer or "").strip()
    if not text:
        return "unclear"
    if len(RE_MULTI.findall(text)) >= 2:
        return "multi"
    tail = tail_of(text)
    neg = bool(NEG.search(tail))
    rest = NEG.sub(" ", tail)
    pos = bool(POS.search(rest)) or (not neg and bool(WEAK.search(rest)))
    return "mixed" if neg and pos else "no" if neg else "yes" if pos else "unclear"


COLS = [view.col("case_id", "Case", "text", "사례"), view.col("class", "Class", "text", "분류"),
        view.col("candidate_use", "Use", "text", "용도"), view.col("law_titles", "Laws", "text", "법령"),
        view.col("units", "Cited provisions", "text", "인용 규정"), view.col("date", "Date", "date", "해석일"),
        view.col("body", "Body", "text", "해석기관"), view.col("title", "Title", "text", "안건명"),
        view.col("question", "Question", "text", "질의"), view.col("conclusion", "Closing sentences", "text", "회답 끝부분"),
        view.col("single_article", "One article", "bool", "단일 조문"), view.col("has_facts", "Facts stated", "bool", "사실관계 있음"),
        view.col("older_than_pinned_text", "Older than the pinned text", "bool", "고정본보다 이전")]
COLS_UNIT = [view.col("uid", "Provision", "unit_id", "규정"), view.col("law_title", "Law", "text", "법령"),
             view.col("cases", "Cases", "int", "사례 수"), view.col("yes", "Yes", "int", "긍정"),
             view.col("no", "No", "int", "부정"), view.col("mixed", "Mixed", "int", "혼재"),
             view.col("multi", "Several questions", "int", "복수 질의"), view.col("unclear", "Unclear", "int", "불명")]


def target_laws(spec: str | None) -> tuple[set[str], list[str]]:
    """Law uids of the target groups named in `spec` (comma separated group names or law uids); default: every default group."""
    doc = json.loads(TARGETS.read_text(encoding="utf-8"))
    names = [x.strip() for x in (spec.split(",") if spec else doc["default"]) if x.strip()]
    out: set[str] = set()
    for n in names:
        if n in doc["groups"]:
            out |= set(doc["groups"][n]["laws"])
        elif re.fullmatch(r"L\d{6}", n):
            out.add(n)
        else:
            raise SystemExit(f"unknown target group or law uid: {n} (groups: {', '.join(doc['groups'])})")
    return out, names


def split_question(text: str) -> tuple[str, str]:
    """(facts, question) of a 질의요지: the last sentence that asks is the question and what precedes it the facts. A text of
    one sentence, or with no asking sentence, is all question."""
    parts = [p.strip() for p in RE_SENT.split(str(text or "").strip()) if p and p.strip()]
    for i in range(len(parts) - 1, -1, -1):
        if RE_ASKS.search(parts[i]):
            return " ".join(parts[:i]), " ".join(parts[i:])
    return "", " ".join(parts)


def cut(text: str, n: int) -> tuple[str, bool]:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return (text[:n], True) if len(text) > n else (text, False)


def answer_cites(graph: Graph, text: str, targets: set[str]) -> list[str]:
    """Units of the target laws that a piece of answer text cites (placed on the corpus, a missing unit on the one above)."""
    out = set()
    for c in graph.cites(text):
        if c["law_uid"] in targets:
            p = graph.place(c)
            if p["unit"] and not p["deleted"]:
                out.add(p["unit"])
    return sorted(out)


def run(job: IJob) -> None:
    a = job.args
    targets, names = target_laws(getattr(a, "targets", None))
    per_class = SAMPLE_PER_CLASS if getattr(a, "sample", None) is None else int(a.sample)
    runs = getattr(a, "runs", None)
    idx = inputs.resolve(getattr(a, "interp_index", None), "interp_index", runs)
    f = inputs.find(idx, e1.CITES) if idx else None
    if f is None:
        raise SystemExit("no interpretation-index run (E1) given or current: run `analysis interp-index` first")
    job.snapshot((*sources.interp_targets(job.cache), "lawList", "eflawList"), required=(sources.MOLEG,))
    graph = Graph(job, sources.old_names(job))
    law_pin = {u: ymd(d.get("effective")) for u, d in graph.laws.items()}
    wanted = {u for u in targets if u in graph.laws}
    absent = sorted(targets - wanted)
    by_key: dict[str, list[dict]] = defaultdict(list)
    for c in jsonl(f):
        if c["law_uid"] in wanted and c["unit"]:
            by_key[c["key"]].append(c)
    job.step("select", "Interpretations that cite a provision of the target laws", "대상 법령의 규정을 인용하는 해석례",
             {"targets": len(wanted), "targets_not_in_graph": len(absent), "interpretations": len(by_key), "index_run": idx.name})
    snap = set(job.snapshot_paths)
    rows: list[dict] = []
    skipped: Counter = Counter()
    for i, key in enumerate(sorted(by_key), 1):
        cs = by_key[key]
        path = cs[0]["path"]
        if path not in snap:
            skipped["not_in_snapshot"] += 1
            continue
        rec = sources.load(job.cache, path)
        if rec is None:
            skipped["unreadable"] += 1
            continue
        job.tick("write cases", i, len(by_key), f"{rec.body} {rec.title[:60]}")
        x = rec.x
        facts, question = split_question(x.get("질의요지"))
        answer, reason = str(x.get("회답") or ""), str(x.get("이유") or "")
        q_units = sorted({c["unit"] for c in cs})
        a_units = sorted(set(answer_cites(graph, answer, wanted)) | set(answer_cites(graph, reason, wanted)))
        units = sorted(set(q_units) | set(a_units))
        klass = classify(answer)
        tail = e1_tail(answer)
        row = {"case_id": rec.key, "class": klass, "candidate_use": USE[klass], "source": rec.source, "body": rec.body,
               "date": rec.date, "case_no": rec.case_no, "title": rec.title, "path": rec.path,
               "law_uids": sorted({u.split(".")[0] for u in units}),
               "law_titles": "; ".join(sorted({graph.title(u) for u in units})), "units": "; ".join(units),
               "units_in_question": q_units, "units_in_answer": a_units, "exact_units": sorted({c["unit"] for c in cs if c["exact"]}),
               "n_articles": len({article_of(u) for u in units}), "single_article": len({article_of(u) for u in units}) == 1,
               "has_facts": len(facts) >= 30, "anonymized": bool(RE_ANON.search(str(x.get("질의요지") or ""))),
               "older_than_pinned_text": bool(rec.date) and any(law_pin.get(u.split(".")[0], "") > rec.date for u in units),
               "conclusion": tail[:300], "has_answer": bool(answer.strip())}
        for name, text in (("facts", facts), ("question", question), ("answer", answer), ("reason", reason)):
            row[name], row[name + "_truncated"] = cut(text, FIELD_CAP[name])
        rows.append(row)
    rows.sort(key=lambda r: (r["class"], r["date"], r["case_id"]))
    by_class = dict(Counter(r["class"] for r in rows))
    o_rows = job.table("rows.jsonl", rows)
    job.step("cases", "One candidate case per interpretation", "해석례마다 후보 사례 하나", {"rows": len(rows), **by_class, **dict(skipped)}, [o_rows])

    units: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        for u in r["units"].split("; ") if r["units"] else []:
            units[u]["cases"] += 1
            units[u][r["class"]] += 1
    unit_rows = [{"uid": u, "law_title": graph.title(u), "cases": c["cases"], **{k: c[k] for k in CLASSES}} for u, c in units.items()]
    unit_rows.sort(key=lambda r: (-r["cases"], r["uid"]))
    o_units = job.table("by_unit.jsonl", unit_rows)
    by_law = Counter()
    for r in rows:
        for u in r["law_uids"]:
            by_law[u] += 1
    job.step("units", "Cases per provision", "규정별 사례 수", {"units": len(unit_rows), "laws": len(by_law)}, [o_units])

    sample: list[dict] = []
    if per_class:
        rnd = random.Random(e1_seed(a))
        for k in CLASSES:
            pool = [r for r in rows if r["class"] == k]
            sample += sorted(rnd.sample(pool, min(per_class, len(pool))), key=lambda r: r["case_id"])
    if sample:
        job.table("sample.jsonl", sample)
    clear = [r for r in rows if r["class"] in ("yes", "no")]
    ready = [r for r in clear if r["single_article"] and r["has_facts"]]
    counts = {"rows": len(rows), "interpretations_citing_targets": len(by_key), "class": by_class,
              "clear_answers": len(clear), "clear_single_article_with_facts": len(ready), "clear_single_article_with_facts_not_older": sum(not r["older_than_pinned_text"] for r in ready),
              "single_article": sum(r["single_article"] for r in rows), "with_facts": sum(r["has_facts"] for r in rows),
              "anonymized_facts": sum(r["anonymized"] for r in rows), "older_than_pinned_text": sum(r["older_than_pinned_text"] for r in rows),
              "units_cited": len(unit_rows), "per_law": {graph.title(u): n for u, n in by_law.most_common()},
              "per_source": dict(Counter(r["source"] for r in rows)), "targets": sorted(wanted), "skipped": dict(skipped),
              "sample_rows": len(sample)}
    job.finish(STAGE, "Official interpretations as candidate test cases", "공식 해석례에서 뽑은 시험 사례 후보",
               METHOD.format(targets=", ".join(names), laws=", ".join(sorted(wanted)), index=idx.name, tail=2,
                             absent=", ".join(absent) or "none"),
               counts, [(o_rows, "Candidate cases", "후보 사례", COLS, rows), (o_units, "Cases per provision", "규정별 사례", COLS_UNIT, unit_rows)],
               meta={"targets": sorted(wanted), "index_run": idx.name},
               chart=("Cases by class", "분류별 사례", [(k, by_class.get(k, 0)) for k in CLASSES]))


def e1_tail(text: str) -> str:
    from lawlean.interp.bai import tail_of
    return tail_of(text)


def e1_seed(a) -> int:
    return int(getattr(a, "seed", None) if getattr(a, "seed", None) is not None else 20261219)


METHOD = """# Official interpretations as candidate test cases (E4)

Source: the interpretations of 법제처 (`expc`) and of every ministry (`*CgmExpc`) in the pinned law.go.kr cache, selected through
the article-level index of E1 (run `{index}`). Targets: {targets} ({laws}). Target laws missing from the graph: {absent}.

1. **Select.** Every interpretation that cites a unit of a target law in its title, question or related-law field (E1's
   citation reading) is one case.
2. **Read.** `질의요지` is the question as asked; its last asking sentence is `question` and the sentences before it are `facts`
   (a single sentence is all question, `has_facts` is false). `회답` is `answer`, `이유` is `reason`. Text is cut at 1,200 to
   1,500 characters (`*_truncated`).
3. **Cited units.** `units_in_question` are the E1 citations; `units_in_answer` are citations of the target laws that the
   reference extractor finds in the answer and the reasons. `units` is their union; `exact_units` are those the question names
   at the level written. A cited unit that does not exist is placed on the closest unit above it.
4. **Class of the answer.** An answer that replies to several numbered questions ("질의 가에 대하여 ... 나에 대하여") is `multi`
   and is not classed further. Otherwise the last {tail} sentences of `회답` are searched for negative wording ("할 수 없",
   "해당하지 않", "할 수 있는 것은 아니", ...) and, in what is left, for affirmative wording ("할 수 있", "가능", "해당한다",
   "하여야 한다", ...): negative only is `no`, affirmative only `yes`, both `mixed`, neither `unclear`. `candidate_use` reads yes
   as a must-pass candidate and no as a must-fail candidate. The wording says nothing about the polarity of the question
   ("is this a violation?" reverses it), so a person decides the use after reading the case.
5. **Flags** for choosing cases: `single_article` (all cited units in one article), `has_facts`, `anonymized` (the question
   hides names with ○○), `older_than_pinned_text` (the answer predates the effective date of the pinned text of a law it
   cites: the wording it read may differ).

Accuracy of the class: a hand check of 30 seeded `yes`/`no` rows from the first run on the main host found the wording to match the
conclusion of the answer in 23 of 30 (about 75%). The misses were a quoted statute at the end of the answer, a negative inside a
concession ("수리할 수 없는 이유가 있다 하더라도 ... 효력이 발생함"), and answers that state a quantity or a fragment. Treat the
class as a way to sort candidates, not as a label.

Caveats: the interpretations answer questions about the law of their day; the pinned text is the one in force at the pin (or the
next one). A case becomes a test only after a person has checked that the facts, the cited text and the answer still agree.
Nothing here is turned into Lean. Rows are candidates, not verdicts.
"""
