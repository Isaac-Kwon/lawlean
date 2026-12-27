# SPDX-License-Identifier: Apache-2.0
"""A trial of sym prompt versions on a sample of articles: labelled targets, seeded sample, request packets, scoring.

No model is called here. `scripts/ir_prompt_trial.py` builds self-contained packets that a runner gives to a model, and
scores the answer files afterwards. A labelled clause is scored by the kind (or skip) of the norm in its slot against
the `ir_kinds` of the reading table. The labels are silver or two-model consensus, so a mismatch is a review candidate.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict

from lawlean.corpus import slots as slots_mod
from lawlean.llmops import penalty_read
from lawlean.lean.symir import CORE_ROLES, SymError, check_alts, check_effects, to_lean
from lawlean.nlp.decompose import _RX as _DECOMPOSE_RX

DECOMPOSE_DELEGATION = _DECOMPOSE_RX["delegation"]

MAIN_READINGS = ("no_power", "no_right", "power")
GUARD_READINGS = ("duty", "prohibition")
STRATA = ("no_power", "no_right", "power", "prohibition", "random")

# what a sentence states, for "should the effect slot be filled": decided on the clause text, before any answer
EFFECT_CUES = {
    "time": re.compile(r"\d+\s*(일|주일|주|개월|년|시간)\s*(이내|이상|이하|이후|전|후|간|내|까지|동안|이\s?(지|경과)|을\s?(넘|초과|경과))|(기간|임기)(은|는)\s*[^.]{0,20}\d"),
    "amount": re.compile(r"\d[\d,]*\s*(억|천만|백만|만|천)?\s*원|100분의\s*\d|1천분의\s*\d|\d+분의\s*\d|\d+\s*배"),
    "extinction": re.compile(r"소멸(한다|된다|하며|되며)|효력을\s*(잃|상실)|실효(된|한)다"),
    "transfer": re.compile(r"(이전|승계|귀속)(된다|한다|하며|되며)"),
    "invalidity": re.compile(r"무효(로|이)|효력이\s*(없|생기지|발생하지)"),
    "validity": re.compile(r"효력(이|은)?\s*(있|생|발생|미친|미치)|효력을\s*(가진|갖)|유효(하|한)"),
    "term": re.compile(r"\d+\s*(일|주|개월|년)(간)?(으로|로)\s*(한다|하되|하며)"),
    "deemed": re.compile(r"(으로|것으로|로)\s*(본다|보며|추정한다)"),
}


def effect_cues(clause: str) -> list[str]:
    return [k for k, rx in EFFECT_CUES.items() if rx.search(clause)]


# ── labels ──────────────────────────────────────────────────────────────────────────────────────────
def select_records(records: list[dict], disputed: set[str]) -> tuple[list[dict], int]:
    """One labelling per span and codebook: the consensus record where there is one, else the first labelling (with
    the second labelling beside it). A span with a record that waits for adjudication and has no consensus is left out;
    → (records, number of spans left out)."""
    spans: dict[tuple, list] = defaultdict(list)
    for r in records:
        spans[(r["uid"], r["start"], r["end"], r["text_sha256"])].append(r)
    out, left = [], 0
    for rs in spans.values():
        agreed = [r for r in rs if r["tier"] == "consensus"]
        if agreed:
            out += agreed
        elif any(r["id"] in disputed for r in rs):
            left += 1
        else:
            out += [r for r in rs if r["lineage"]["source"] != "relabel"]
    return out, left


# ── sampling ────────────────────────────────────────────────────────────────────────────────────────
def seeded(seed: str, *parts) -> str:
    return hashlib.sha256("\x1f".join([seed, *map(str, parts)]).encode("utf-8")).hexdigest()


def law_side(seed: str, law: str, dev_share: float) -> str:
    return "DEV" if int(seeded(seed, "side", law)[:8], 16) / 0xFFFFFFFF < dev_share else "TEST"


def stratum_order(seed: str, stratum: str, targets: dict[str, list[dict]]) -> list[str]:
    """Articles that can serve a stratum, those with a consensus clause of it first, seeded order inside."""
    if stratum == "random":
        return sorted(targets, key=lambda k: seeded(seed, stratum, k))
    found = []
    for key, rows in targets.items():
        mine = [r for r in rows if r["reading"] == stratum]
        if mine:
            found.append((0 if any(r["tier"] == "consensus" for r in mine) else 1, seeded(seed, stratum, key), key))
    return [k for _, _, k in sorted(found)]


def draw(orders: dict[str, list[str]], quota: dict[str, int], fits, law_cap: int, taken: set[str]) -> list[tuple[str, str]]:
    """[(article key, stratum)] taking `quota` articles per stratum in order; `fits(key)` is asked once per try."""
    per_law: Counter = Counter()
    out = []
    for stratum, n in quota.items():
        got = 0
        for key in orders[stratum]:
            if got >= n:
                break
            law = key.split(".")[0]
            if key in taken or per_law[law] >= law_cap or not fits(key):
                continue
            taken.add(key)
            per_law[law] += 1
            out.append((key, stratum))
            got += 1
    return out


def pick_effect(seed: str, keys: list[str], cues: dict[str, list[str]], n: int) -> list[str]:
    """`n` of the keys whose text states an effect, round-robin over the kinds of cue so that rare kinds are in."""
    queues = {c: sorted((k for k in keys if c in cues.get(k, [])), key=lambda k: seeded(seed, "effect", c, k))
              for c in EFFECT_CUES}
    out: list[str] = []
    while len(out) < n and any(queues.values()):
        for c, q in sorted(queues.items(), key=lambda kv: len(kv[1])):
            while q and q[0] in out:
                q.pop(0)
            if q and len(out) < n:
                out.append(q.pop(0))
    return out


# ── packets ─────────────────────────────────────────────────────────────────────────────────────────
is_added = slots_mod.is_added


def remap(spans: list[dict], uid: str, start: int, end: int) -> str | None:
    """The slot of a split segmentation that holds a labelled clause: the one whose span in that unit overlaps it
    most (the first on a tie), None when none does."""
    best = max((s for s in spans if s["uid"] == uid), key=lambda s: min(s["end"], end) - max(s["start"], start), default=None)
    return best["slot"] if best and min(best["end"], end) > max(best["start"], start) else None


def unsplit_spans(spans: list[dict]) -> list[dict]:
    """The unsplit segmentation from split spans: a cut clause gets its parts back; a proviso's own slot is dropped."""
    out: list[dict] = []
    for s in spans:
        if not s.get("added"):
            out.append(dict(s))
        elif not s.get("from_proviso") and out:
            out[-1]["end"] = max(out[-1]["end"], s["end"])
            out[-1]["clause"] = out[-1]["clause"] + " " + s["clause"]
    return out


def wrong_delegation(answer: dict | None, spans: list[dict]) -> list[str]:
    """Slots skipped as delegation whose own clause does not end in "…으로 정한다" (decided by the rule of
    nlp.decompose, before any answer; a proviso or parenthesis after the predicate is allowed)."""
    return [s["slot"] for s in spans if outcome(answer, s["slot"]) == "skip:delegation"
            and not DECOMPOSE_DELEGATION.search(s["clause"])]


def user_packet(store, law: str, key: str, art: dict, hints, split: bool = False, provisos: int = 0) -> tuple[list[dict], str]:
    """(slots, packet) as scripts/13_sym_run.py builds them."""
    sl = slots_mod.article_slots(store.base(law), art, **({"split": True} if split else {}), **({"provisos": provisos} if provisos else {}))
    hint, _ = hints(art)
    return sl, (store.article_packet(law, key, art) + "\n" + slots_mod.render(sl) +
                "\n[규칙 분해 힌트 — 술어마다 한 절. 규칙판정이 붙은 슬롯은 skip 으로]\n" + hint)


def split_template(tmpl: str, fragment: str = "") -> tuple[str, str]:
    """(instructions, per-article tail with {lexicon} and {packet}), a fragment going before the lexicon section."""
    cut = tmpl.index("### 어휘 목록")
    head = tmpl[:cut].rstrip() + "\n"
    if fragment:
        head += "\n" + fragment.rstrip() + "\n"
    return head, tmpl[cut:]


def packet_text(system: str, head: str, tail: str, articles: list[dict], answer_path: str) -> str:
    n = len(articles)
    out = [system.rstrip(), "", head.rstrip(), "",
           f"## 답 쓰는 법",
           f"아래에 서로 독립인 작업 {n}개가 있다 (작업 하나 = 조문 하나). 작업마다 위 '출력' 형식의 JSON 객체를 **한 줄** 로 만들고, "
           f"맨 앞에 \"article\" 키(그 작업의 조문 ID)를 더한다: "
           f"{{\"article\":\"L000000.A1\",\"vocab\":[…],\"norms\":[…],\"sanctions\":[…],\"deemings\":[…]}}",
           f"줄 {n}개를 순서대로 아래 파일에 UTF-8 로 쓴다. 설명·코드 펜스·빈 줄은 쓰지 않는다. 어휘는 작업마다 따로다: "
           f"그 작업의 어휘 목록에 있는 것과 그 작업에서 새로 선언한 것만 쓴다.",
           f"답 파일: {answer_path}", ""]
    for i, a in enumerate(articles, 1):
        out += [f"## 작업 {i}/{n} — 조문 {a['key']}",
                tail.replace("{lexicon}", a["lexicon"]).replace("{packet}", a["packet"]).rstrip(), ""]
    return "\n".join(out)


# ── answers ─────────────────────────────────────────────────────────────────────────────────────────
def read_answers(text: str) -> tuple[dict[str, dict], list[str]]:
    """{article: answer} of an answer file and the lines that are not a JSON object with "article"."""
    out, bad = {}, []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("```"):
            continue
        try:
            obj = json.loads(s)
            key = obj.pop("article")
        except (ValueError, KeyError, AttributeError, TypeError):
            bad.append(s[:200])
            continue
        if isinstance(key, str):
            out[key] = obj
    return out, bad


def validate(trial, ans: dict, art: dict) -> dict:
    """The pipeline's judgement of a first try (names already in the lexicon are reused), and whether it also
    passes with the automatic repairs off. art: key, law, slots, lex."""
    ans = copy.deepcopy(ans)
    lex = art["lex"]
    known = {v["name"] for v in lex}
    try:
        ans["vocab"] = [v for v in ans.get("vocab") or [] if not (isinstance(v, dict) and v.get("name") in known)]
        vocab = [{k: v for k, v in b.items() if not k.startswith("_")} for b in lex]
        doc, errs = trial.check(ans, art["key"], art["slots"], vocab, art["law"],
                                {"norms": [], "sanctions": [], "deemings": []})
    except Exception as e:  # noqa: BLE001 — a malformed answer is a failed try, as in the run
        return {"ok": False, "strict": False, "errors": [f"{type(e).__name__}: {str(e)[:120]}"]}
    strict = False
    if not errs and not any(n.get("_autoskip") for n in ans.get("norms") or [] if isinstance(n, dict)):
        try:
            clean = {k: v for k, v in doc.items() if not k.startswith("_")}
            _, st = to_lean(copy.deepcopy(clean), allow_dangling=True, autofix=False)
            strict = True
        except (SymError, KeyError, TypeError, ValueError) as e:
            errs_strict = f"strict: {e}"
            return {"ok": True, "strict": False, "errors": [errs_strict]}
    return {"ok": not errs, "strict": strict, "errors": errs}


def outcome(ans: dict | None, slot: str) -> str:
    """The kind, or skip:<x>, the answer gives the slot; "missing" without one."""
    for n in (ans or {}).get("norms") or []:
        if isinstance(n, dict) and n.get("slot") == slot:
            if n.get("skip"):
                return f"skip:{n['skip']}"
            return str(n.get("kind") or "missing")
    return "missing"


def correct(got: str, reading: str, allowed: str) -> bool:
    return got in allowed.split("|") or (reading == "factual" and got.startswith("skip:"))


# ── statistics ──────────────────────────────────────────────────────────────────────────────────────
def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if not n:
        return 0.0, 1.0
    p = k / n
    mid = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    d = 1 + z * z / n
    return max(0.0, (mid - half) / d), min(1.0, (mid + half) / d)


def mcnemar(pairs: list[tuple[bool, bool]]) -> dict:
    """pairs: (correct in the first arm, correct in the second). Exact two-sided p on the discordant pairs."""
    b = sum(1 for x, y in pairs if x and not y)
    c = sum(1 for x, y in pairs if y and not x)
    n = b + c
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0
    return {"n": len(pairs), "only_first": b, "only_second": c, "p_exact": round(p, 6),
            "first": sum(x for x, _ in pairs), "second": sum(y for _, y in pairs)}


def rng(seed: str, *parts) -> random.Random:
    return random.Random(int(seeded(seed, *parts)[:16], 16))


def core_lexicon_names() -> set[str]:
    return set(CORE_ROLES)


def readings_of(ans: dict | None, art: dict) -> dict[str, dict]:
    """{slot: {"p": the probability of the first reading or None, "alts": [(kind or skip:x, p)] that hold,
    "problems": n}} of one answer with the alts part."""
    if not ans:
        return {}
    lex = art["lex"]
    known = {v["name"] for v in lex}
    vocab = [{k: v for k, v in b.items() if not k.startswith("_")} for b in lex] + \
        [v for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("name") not in known
         and isinstance(v.get("arity"), int)]
    units = {s["slot"]: s["unit"] for s in art["slots"]}
    out = {}
    for n in ans.get("norms") or []:
        if not isinstance(n, dict) or n.get("slot") not in units:
            continue
        entry = dict(n, id=f"{art['key'].split('.', 1)[1]}.{n['slot']}", src=units[n["slot"]])
        try:
            kept, problems = check_alts(entry, vocab, art["law"])
        except Exception as e:  # noqa: BLE001 — a malformed entry has no usable alt
            kept, problems = [], [f"{type(e).__name__}: {e}"]
        p = n.get("p")
        out[n["slot"]] = {"p": p if isinstance(p, (int, float)) and not isinstance(p, bool) and 0 <= p <= 1 else None,
                          "alts": [(f"skip:{a['skip']}" if a.get("skip") else a.get("kind") or
                                    (n.get("kind") or "missing"), a["p"]) for a in kept], "problems": len(problems)}
    return out


P_BANDS = ((0.0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 0.95), (0.95, 1.01))
GAP_BANDS = ((-1.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01))


def alt_report(readings: dict[str, dict], clauses: list[dict]) -> dict:
    """readings: {article: readings_of}; clauses: labelled main clauses {key, slot, ok, reading, allowed}."""
    slots = [r for a in readings.values() for r in a.values()]
    with_alt = [r for r in slots if r["alts"]]
    gaps = [r["p"] - r["alts"][0][1] for r in with_alt if r["p"] is not None]
    wrong = [c for c in clauses if not c["ok"]]
    found = [c for c in wrong if any(correct(k, c["reading"], c["allowed"])
                                     for k, _ in readings.get(c["key"], {}).get(c["slot"], {}).get("alts", []))]
    band = lambda xs, lo, hi: [x for x in xs if lo <= x < hi]
    by_p = {}
    for lo, hi in P_BANDS:
        sel = [c for c in clauses if (p := readings.get(c["key"], {}).get(c["slot"], {}).get("p")) is not None and lo <= p < hi]
        if sel:
            by_p[f"{lo:.2f}-{min(hi, 1):.2f}"] = {"right": sum(c["ok"] for c in sel), "n": len(sel)}
    return {"slots": len(slots), "slots_without_p": sum(r["p"] is None for r in slots), "slots_with_alt": len(with_alt),
            "alts_kept": sum(len(r["alts"]) for r in slots), "problems_or_dropped": sum(r["problems"] for r in slots),
            "p1_minus_p2": {f"{max(lo, 0):.1f}-{min(hi, 1):.1f}": len(band(gaps, lo, hi)) for lo, hi in GAP_BANDS},
            "clauses": len(clauses), "first_wrong": len(wrong), "right_kind_among_alts_when_wrong": len(found),
            "right_share_by_p": by_p}


def sanction_problems(ans: dict | None, art: dict) -> list[str]:
    """Slots given as skip:sanction that no entry of `sanctions` covers. An entry covers a slot when its `src` or `id`
    names the slot's unit, a unit inside it or one around it (from the article down)."""
    units = {s["slot"]: s["unit"] for s in art["slots"]}
    refs = []
    for e in (ans or {}).get("sanctions") or []:
        for v in (e.get("src"), e.get("id")) if isinstance(e, dict) else ():
            if isinstance(v, str):
                v = v if v.startswith(art["law"] + ".") else f"{art['law']}.{v}"
                if ".A" in v:
                    refs.append(v)
    out = []
    for n in (ans or {}).get("norms") or []:
        if isinstance(n, dict) and "sanction" in (n.get("skip"), n.get("kind")) and n.get("slot") in units:
            u = units[n["slot"]]
            if not any(r == u or r.startswith(u + ".") or u.startswith(r + ".") for r in refs):
                out.append(f"{n['slot']}: skip:sanction 인데 sanctions 에 그 문장({u})의 항목이 없음 (위반 대상을 몰라도 항목을 쓴다)")
    return out


# ── sym/p5: what the packet marks and what the answer is asked again for ─────────────────────────────
# Slots whose wording calls for an effect entry (or `"effect":"none"` with a reason). Read on the clause in its final
# form ("없으며" as "없다"); sanction, delegation, definition and mutatis slots are never marked.
EFFECT_MARKS = {
    "cannot": re.compile(r"(수\s?없다|못한다)\s*\.?$"),
    "period": re.compile(r"\d+\s*(일|주일|주|개월|년|시간)\s*(이내|이상|이하|이후|전|후|간|내|까지|동안|이\s?(지|경과)|을\s?(넘|초과|경과))"
                         r"|(기간|임기)(은|는)\s*[^.]{0,30}\d"),
    "amount": re.compile(r"\d[\d,]*\s*(억|천만|백만|만|천)?\s*(원|명|퍼센트)|100분의\s*\d|1천분의\s*\d|\d+분의\s*\d|\d+\s*배"
                         r"|한도로\s*(한|하)|초과(하지|할 수)|넘(지|을 수)"),
    "reduction": re.compile(r"(공제|감면|면제)(받|할|한|된|될|하)"),
    "lapse": re.compile(r"소멸|실효(?!성)|효력(을|은|이)\s*[^.]{0,6}?(잃|상실|있|없|생|발생|정지)|무효|당연(히)?\s*(퇴직|해임|상실|종료)"),
    "deemed": re.compile(r"(본다|추정한다)\s*\.?$"),
    "apply": re.compile(r"적용(하지|되지)\s*(아니|않)"),
    "transfer": re.compile(r"(귀속|승계)(한다|된다|하며|되며)"),
}
UNMARKED_HINTS = ("sanction", "delegation", "definition", "mutatis")


def effect_marks(clause: str, hint: str) -> list[str]:
    if hint in UNMARKED_HINTS:
        return []
    final = slots_mod._to_final(clause)
    return [k for k, rx in EFFECT_MARKS.items() if rx.search(final)]


def cannot_clause(clause: str) -> bool:
    return bool(EFFECT_MARKS["cannot"].search(slots_mod._to_final(clause)))


def lead_of(text: str, start: int) -> str:
    """What the sentence says before a clause that was cut out of it ("" for a clause that starts its sentence)."""
    at = 0
    for sentence in slots_mod.sentences(text):
        b = text.find(sentence, at)
        if b < 0 or b > start:
            break
        at = b + len(sentence)
        if b <= start < at:
            return text[b:start].strip(" ,")
    return ""


# ── sym/p9 ──────────────────────────────────────────────────────────────────────────────────────────
# a sentence that names the person it is about ("…한 자는", "…인 사람은"): then a bar or an incapacity has a holder
_PERSON_SUBJECT = re.compile(r"(?:(?<=[\s)])(?:자|사람)|공무원)(?:은|는)(?![가-힣])")
# an item of "…하기 위하여 … 둔다": what a body is set up for. Its kind is constitutive, decided here once
_SET_UP_FOR = re.compile(r"(?:하기|하기에)\s*위하(?:여|기 위하여)[^.]*?(?:둔다|설치한다)")
_EFFORT = re.compile(r"노력하여야\s*한다\s*\.?$")


def _sentence_of(s: dict) -> str:
    text = s.get("text") or ""
    return lead_of(text, s["start"]) + " " + text[s["start"]:s["end"]] if s["start"] else text[:s["end"]]


def p9_notes(spans: list[dict], items: dict[str, str]) -> dict:
    """What code knows for certain about slots. `spans` as for `slot_notes`; `items`: slot -> the lead sentence of the
    list whose item it is. {"named": [slot], "set_up": [slot], "effort": [slot], "after": {slot: the sentence before}}."""
    named, set_up, effort, after = [], [], [], {}
    for s in spans:
        sentence = _sentence_of(s)
        if _PERSON_SUBJECT.search(" " + sentence):
            named.append(s["slot"])
        if _SET_UP_FOR.search(items.get(s["slot"], "")):
            set_up.append(s["slot"])
        if _EFFORT.search(slots_mod._to_final((s.get("text") or "")[s["start"]:s["end"]].strip(" ,"))):
            effort.append(s["slot"])
        text = s.get("text") or ""
        if s["start"] and sentence.lstrip().startswith("이 경우"):
            before = slots_mod.sentences(text[:text.find("이 경우", max(0, s["start"] - 5))] if "이 경우" in text else "")
            if before:
                after[s["slot"]] = before[-1]
    return {"named": named, "set_up": set_up, "effort": effort, "after": after}


def set_kinds(ans: dict | None, set_up: list[str]) -> int:
    """The kind of an item of "…하기 위하여 … 둔다" is constitutive, whatever the answer chose among the norm kinds."""
    n = 0
    for x in (ans or {}).get("norms") or []:
        if isinstance(x, dict) and x.get("slot") in (set_up or []) and not x.get("skip") and x.get("kind") != "constitutive":
            x["kind"] = "constitutive"
            n += 1
    return n


def soft_problems(ans: dict | None, req: dict) -> list[str]:
    """Asked once, never a reason to lose an answer, and only where certain."""
    out = [f"{slot}: 문장에 주어가 있는데 {e.get('kind')} 효과의 holder 가 비었다 — 그 효과를 받는 이를 원문 말로 쓴다"
           for slot in req.get("named") or [] for e in effects_of(ans, slot)
           if isinstance(e, dict) and e.get("kind") in ("bar", "incapable") and not str(e.get("holder") or "").strip()]
    for x in (ans or {}).get("norms") or []:
        if isinstance(x, dict) and x.get("slot") in (req.get("effort") or []) and not x.get("skip") \
                and "노력" not in str(x.get("act")):
            out.append(f"{x['slot']}: \"노력하여야 한다\" 는 노력 의무다 — act 의 술어가 노력을 말해야 한다")
    return out


def _quoted(value, body: str) -> bool:
    return isinstance(value, str) and bool(value.strip()) \
        and (value.strip() == "none" or re.sub(r"\s", "", value.strip(" .…")) in body)


def quote_problems(ans: dict | None, text: str) -> list[str]:
    """`when` and `to` of a deeming (required: a quote or "none"), and the base of an aggravation."""
    body = re.sub(r"\s", "", text or "")
    out = []
    for d in (ans or {}).get("deemings") or []:
        if not isinstance(d, dict):
            continue
        for key in ("when", "to"):
            if not _quoted(d.get(key), body):
                out.append(f'deemings {d.get("id")}: {key} 는 원문을 그대로 자른 말 또는 "none" (반드시 쓴다)')
    for s in (ans or {}).get("sanctions") or []:
        a = s.get("aggravate") if isinstance(s, dict) else None
        if isinstance(a, dict) and not (_quoted(a.get("of"), body) and a.get("of") != "none"):
            out.append(f"sanctions {s.get('id')}: aggravate.of 는 가중의 바탕을 원문 그대로")
    return out


# the fields an answer is read through: a value of another type here is an error of the answer, said before any check
def shape_problems(ans) -> list[str]:
    if not isinstance(ans, dict):
        return ["answer is not an object"]
    out = []
    text = lambda x, *keys: [k for k in keys if k in x and not isinstance(x[k], str)]
    for coll, keys in (("vocab", ("name", "kind")), ("norms", ("slot", "kind", "skip", "subject", "cond", "act", "exempt",
                       "alt", "tgt_class", "obj_class")), ("sanctions", ("id", "src", "sort", "subject", "trigger", "combine")),
                       ("deemings", ("id", "src", "as", "who"))):
        rows = ans.get(coll)
        if rows is None:
            continue
        if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows):
            out.append(f"{coll} is not a list of objects")
            continue
        for i, x in enumerate(rows, 1):
            out += [f"{coll} {i}: {k} is not a string" for k in text(x, *keys) if x[k] is not None]
            effects = x.get("effect")
            for e in effects if isinstance(effects, list) else []:
                if isinstance(e, dict):
                    out += [f"{coll} {i} effect: {k} is not a string" for k in text(e, "kind", "until", "holder")]
            items = x.get("penalties")
            if items is not None and (not isinstance(items, list) or not all(isinstance(p, dict) for p in items)):
                out.append(f"{coll} {i}: penalties is not a list of objects")
                continue
            for p in items or []:
                out += [f"{coll} {i} penalty: {k} is not a string" for k in text(p, "kind", "unit", "per", "set_by")]
                out += [f"{coll} {i} penalty: {k} holds something that is no number" for k in ("ratio", "min_ratio")
                        if isinstance(p.get(k), list) and not all(isinstance(x, (int, float)) for x in p[k])]
            scope = x.get("scope")
            if coll == "deemings" and scope is not None and not isinstance(scope, dict):
                out.append(f"{coll} {i}: scope is not an object")
    return out


def slot_notes(spans: list[dict]) -> dict:
    """{"marked": {slot: cues}, "cannot": [slot], "leads": {slot: lead}} from irscore.slot_spans(..., split=True) and the
    slot hints merged in as "hint"."""
    marked, cannot, leads = {}, [], {}
    for s in spans:
        text = s.get("text") or ""
        clause = text[s["start"]:s["end"]].strip(" ,")
        cues = effect_marks(clause, s["hint"])
        if cues:
            marked[s["slot"]] = cues
        if cannot_clause(clause):
            cannot.append(s["slot"])
        lead = lead_of(text, s["start"]) if s["start"] else ""
        if lead:
            leads[s["slot"]] = lead
    return {"marked": marked, "cannot": cannot, "leads": leads}


def annotate(packet: str, notes: dict) -> str:
    """The slot lines of a packet with the effect mark and, under a cut slot, the part of its sentence before it."""
    out = []
    for line in packet.split("\n"):
        m = re.match(r"  (N\d+[a-z]?) \S+ \(", line)
        slot = m.group(1) if m else None
        out.append(line + (" ⟨효과⟩" if slot in notes["marked"] else ""))
        if slot in notes["leads"]:
            out.append(f"      (이어받음 — 같은 문장의 앞부분: {notes['leads'][slot]})")
        if slot in notes.get("after", {}):                          # sym/p9
            out.append(f"      (앞 문장 — 그 조건은 이 문장에도 걸린다: {notes['after'][slot]})")
        if slot in notes.get("penalties", {}):                      # sym/p6
            out.append("      " + penalty_read.note_of(notes["penalties"][slot]))
    return "\n".join(out)


# A constitutive reading of "수 없다" must say the bar: a negation in act, or a predicate whose name says it
BAR_NAME = re.compile(r"불가|불능|무효|없|않|아니|못|금지|배제|제외|제한|상실|부적격|결격|불허|불인정|부존재|불성립|불복불가")
_PREDICATE = re.compile(r"([^\s()∀∃¬∧∨→↔.,=≠{}\[\]@⊤⊥]+)\(")


def negation_problems(ans: dict | None, cannot: list[str]) -> list[str]:
    out = []
    for n in (ans or {}).get("norms") or []:
        if not isinstance(n, dict) or n.get("slot") not in cannot or n.get("skip") or n.get("kind") != "constitutive":
            continue
        act = str(n.get("act") or "")
        if "¬" in act or "⊥" in act or any(BAR_NAME.search(p) for p in _PREDICATE.findall(act)):
            continue
        out.append(f"{n['slot']}: \"수 없다\" 를 constitutive 로 읽었는데 act 가 막힘을 말하지 않는다 (행위만 쓰면 뜻이 뒤집힌다). "
                   "막힘을 이름으로 한 술어(…불가·…없음·…금지)를 쓰거나 ¬ 를 붙인다")
    return out


def mark_problems(ans: dict | None, marked: dict) -> list[str]:
    """Marked slots that have neither an effect entry nor `"effect":"none"` with a reason."""
    got = {n.get("slot"): n for n in (ans or {}).get("norms") or [] if isinstance(n, dict)}
    out = []
    for slot in marked:
        n = got.get(slot, {})
        e = n.get("effect")
        if not (isinstance(e, list) and e) and not (e == "none" and str(n.get("effect_none") or "").strip()):
            out.append(f'{slot}: ⟨효과⟩ 표시 슬롯에 effect 가 없다 — 항목을 쓰거나 "effect":"none","effect_none":"이유"')
    return out


def effects_of(ans: dict | None, slot: str) -> list:
    for n in (ans or {}).get("norms") or []:
        if isinstance(n, dict) and n.get("slot") == slot:
            e = n.get("effect")
            return e if isinstance(e, list) else ([e] if e and e != "none" else [])
    return []


def effect_problems(ans: dict | None, text: str) -> list[str]:
    return [p for n in (ans or {}).get("norms") or [] if isinstance(n, dict) for p in check_effects(n, text)]
