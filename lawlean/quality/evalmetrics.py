# SPDX-License-Identifier: Apache-2.0
"""Accuracy metrics for LLM output without human labels (schema errors, language mixing, invented IDs, agreement with the rule-based graph and across settings) plus scoring against gold labels.

[한국어]
LLM 결과 정확도 지표 (사람 라벨 없이 자동으로 잴 수 있는 것 + gold set 채점).

자동 지표 (결과 하나마다 계산해서 설정별 평균)
  schema_err   JSON Schema 위반 (required / enum / type) — 표준 라이브러리만으로 간이 검사
  lang_mix     한국어·영문(ASCII)·원문에 있던 한자 외의 문자(중국어 간체/원문에 없는 한자, 일본어 가나, 키릴 등)가 섞임
  bad_id       ir/refcheck 가 낸 단위 ID 가 실제로 없음 (지어낸 ID) 비율
  bad_source   ir norms[].source 가 그 조문 밖이거나 없는 ID
  ref_recall / ref_precision
               규칙 기반 참조 그래프(02)와 ir 의 refs 를 조 단위로 비교. 규칙 쪽도 완벽하지 않으므로
               "일치도"로 읽는다 (낮으면 둘 중 하나가 틀림 → 표본을 열어 볼 것)
  agree        기준 설정(첫 번째 설정)과 같은 답을 냈는지 (classify: category / ir: category+규범 종류 / refcheck: broken 판정)
gold (사람이 고친 정답, gold/*.jsonl)
  classify  category 정확도
  ir        category 정확도, 규범 종류(multiset) F1, refs F1 (조 단위)
  refcheck  surface 별 broken 판정 정확도
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

RE_ID = re.compile(r"^[LROJ][0-9A-Za-z_]+(?:@\d+)?(?:\.[A-Z]+\d+(?:_\d+)?)*$")
RE_FOREIGN = re.compile(r"[぀-ヿЀ-ӿ฀-๿؀-ۿ]")  # 가나·키릴·태국·아랍
RE_HAN = re.compile(r"[一-鿿㐀-䶿]")


# ---------- 스키마 ----------
def schema_errors(obj: Any, schema: dict, path: str = "$") -> list[str]:
    errs: list[str] = []
    t = schema.get("type")
    types = t if isinstance(t, list) else [t] if t else []
    pymap = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None),
             "integer": int, "number": (int, float)}
    if types and not any(isinstance(obj, pymap[x]) and not (x in ("integer", "number") and isinstance(obj, bool))
                         for x in types if x in pymap):
        return [f"{path}: type {types}"]
    if "enum" in schema and obj not in schema["enum"]:
        errs.append(f"{path}: enum {str(obj)[:30]}")
    if isinstance(obj, dict):
        for k in schema.get("required", []):
            if k not in obj:
                errs.append(f"{path}.{k}: required")
        for k, sub in (schema.get("properties") or {}).items():
            if k in obj:
                errs += schema_errors(obj[k], sub, f"{path}.{k}")
    if isinstance(obj, list) and "items" in schema:
        for i, x in enumerate(obj[:200]):
            errs += schema_errors(x, schema["items"], f"{path}[{i}]")
    return errs


# ---------- 문자열 / ID 모으기 ----------
def strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in strings(v)]
    if isinstance(obj, list):
        return [s for v in obj for s in strings(v)]
    return []


def lang_mix(result: Any, prompt: str) -> list[str]:
    """원문(prompt)에 없는 외국 문자. 법령에 쓰인 한자는 허용."""
    src_han = set(RE_HAN.findall(prompt))
    bad = []
    for s in strings(result):
        for ch in RE_FOREIGN.findall(s):
            bad.append(ch)
        for ch in RE_HAN.findall(s):
            if ch not in src_han:
                bad.append(ch)
    return bad


def ids_in(result: Any, keys=("source", "refs", "target", "src")) -> list[str]:
    out: list[str] = []

    def walk(o: Any) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if k in keys:
                    for s in (v if isinstance(v, list) else [v]):
                        if isinstance(s, str) and RE_ID.match(s.strip()):
                            out.append(s.strip())
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(result)
    return out


def art_of(uid: str) -> str:
    """L011357.A15.P1.I2 → L011357.A15 (조 단위로 비교)."""
    parts = uid.split(".")
    return ".".join(parts[:2]) if len(parts) >= 2 else uid


def signature(task: str, r: dict) -> Any:
    if task == "classify":
        return r.get("category")
    if task == "ir":
        return (r.get("category"), tuple(sorted(n.get("kind", "") for n in r.get("norms") or [] if isinstance(n, dict))))
    if task == "refcheck":
        return tuple(sorted((d.get("surface"), bool(d.get("broken"))) for d in r.get("decisions") or [] if isinstance(d, dict)))
    if task == "holding":
        return tuple(sorted(h.get("rule_type", "") for h in r.get("holdings") or [] if isinstance(h, dict)))
    return None


SOFT_PARTS = {
    "ir": {"category": lambda r: r.get("category"),
           "count": lambda r: len(r.get("norms") or []),
           "kinds": lambda r: tuple(sorted({n.get("kind", "") for n in r.get("norms") or [] if isinstance(n, dict)}))},
    "classify": {"category": lambda r: r.get("category")},
}


def short_sig(task: str, r: dict) -> str:
    if task == "ir":
        return f"{r.get('category')} {[n.get('kind') for n in r.get('norms') or [] if isinstance(n, dict)]}"
    return str(signature(task, r))[:120]


def mix_context(result: Any, bad: list[str]) -> str:
    """The first string value containing a mixed-in character (for reports)."""
    chars = set(bad)
    for s in strings(result):
        if any(c in chars for c in s):
            i = min(s.index(c) for c in chars if c in s)
            return s[max(0, i - 30): i + 30]
    return ""


# ---------- 한 결과 채점 ----------
def score_one(task: str, key: str, result: dict, prompt: str, schema: dict, store) -> dict:
    m: dict[str, Any] = {}
    m["schema_err"] = bool(schema_errors(result, schema)) if schema else False
    m["lang_mix"] = bool(lang_mix(result, prompt))
    ids = ids_in(result)
    if ids and store is not None:
        bad = [i for i in ids if store.unit_text(i) is None and i not in store.laws]
        m["bad_id"] = len(bad) / len(ids)
    if task == "ir" and store is not None:
        srcs = [n.get("source", "") for n in result.get("norms") or [] if isinstance(n, dict)]
        if srcs:
            m["bad_source"] = sum(1 for s in srcs if not (s == key or s.startswith(key + "."))
                                  or store.unit_text(s) is None) / len(srcs)
        rule = {art_of(e["dst"]) for e in store.edges_from(key)
                if e.get("kind") == "ref" and e.get("dst") and not e.get("ambiguous") and art_of(e["dst"]) != key}
        llm = {art_of(i) for i in ids_in(result, ("refs",))} - {key}
        if rule:
            m["ref_recall"] = len(rule & llm) / len(rule)
        if llm:
            m["ref_precision"] = len(rule & llm) / len(llm)
    return m


def mean_metrics(ms: list[dict]) -> dict:
    out = {}
    for k in ("schema_err", "slot_ok", "lang_mix", "bad_id", "bad_source", "ref_recall", "ref_precision"):
        vals = [float(m[k]) for m in ms if k in m]
        out[k] = round(sum(vals) / len(vals), 3) if vals else None
    return out


# ---------- gold ----------
def load_gold(path: Path) -> dict[str, dict]:
    g = {}
    if path and path.exists():
        for line in path.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if r.get("labeled"):
                    g[r["key"]] = r["gold"]
    return g


def _f1(a: Counter, b: Counter) -> float:
    if not a and not b:
        return 1.0
    tp = sum((a & b).values())
    p = tp / sum(b.values()) if b else 0
    r = tp / sum(a.values()) if a else 0
    return 2 * p * r / (p + r) if p + r else 0.0


def _as_list(x: Any) -> list:
    return [x] if isinstance(x, str) and x else list(x or []) if isinstance(x, list) else []


def _bigrams(s: str) -> set:
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def _name_match(a: str, b: str) -> bool:
    """Same name in other words: one contains the other ("손해" / "그 손해"), or character-bigram Dice ≥ 0.5
    ("유출된 개인정보의 항목" / "유출등이 된 개인정보의 항목")."""
    a, b = _norm_name(a), _norm_name(b)
    if not a or not b or a == "-" or b == "-":
        return a == b
    if a in b or b in a:
        return True
    x, y = _bigrams(a), _bigrams(b)
    return 2 * len(x & y) / (len(x) + len(y)) >= 0.5


def _soft_f1(gold_norms, full: dict, axis: str) -> float:
    """F1 over (slot, name) pairs where names match by _name_match (each gold name used once)."""
    tp = ng = nm = 0
    for g in gold_norms:
        gl = [str(x) for x in _as_list(g.get(axis))]
        ml = [str(x) for x in _as_list((full.get(g.get("slot")) or {}).get(axis))]
        ng += len(gl); nm += len(ml)
        left = list(gl)
        for m in ml:
            hit = next((x for x in left if _name_match(x, m)), None)
            if hit is not None:
                left.remove(hit); tp += 1
    if not ng and not nm:
        return 1.0
    p = tp / nm if nm else 0.0
    r = tp / ng if ng else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def _norm_name(x: str) -> str:
    return "".join(str(x).split()).replace("ㆍ", "·")


def _gold_amb(sc: dict) -> bool:
    """Gold label ambiguous: explicit flag, or its own scores [s1, s2] with margin < 0.2 / s1 < 0.5."""
    if not sc:
        return False
    if "ambiguous" in sc:
        return bool(sc["ambiguous"])
    v = sc.get("scores") or []
    if len(v) >= 2:
        return (v[0] - v[1]) < 0.2 or v[0] < 0.5
    return False


def score_gold(task: str, gold: dict, result: dict, key: str | None = None) -> dict:
    s: dict[str, float] = {}
    key = key or result.get("article") or ""
    if "category" in gold:
        s["category_acc"] = float(result.get("category") == gold["category"])
    if "category" in gold and task == "ir":
        # gold may carry its own runner-up: when the gold label itself is ambiguous, either gold label counts (lenient)
        gcs = gold.get("category_score") or (gold.get("ir") or {}).get("category_score") or {}
        ok_set = {gold["category"]} | ({gcs["alt"]} if _gold_amb(gcs) and gcs.get("alt") else set())
        s["category_acc_lenient"] = float(result.get("category") in ok_set)
        s["category_gold_ambiguous"] = float(_gold_amb(gcs))
        cs = result.get("category_score") or {}
        if cs:  # only when the model scored the category itself (v3 derives it from norm roles: no score)
            s["category_top2"] = float(gold["category"] in (result.get("category"), cs.get("alt")))
            s["category_margin"] = cs.get("margin", 1.0)
            amb = bool(cs.get("ambiguous"))
            s["category_ambiguous"] = float(amb)
            s["category_acc_" + ("ambiguous" if amb else "confident")] = s["category_acc"]
    if "category" in gold and task == "ir":
        # per-paragraph category: each paragraph takes its part's category, or the article category
        gp = gold.get("category_parts") or (gold.get("ir") or {}).get("category_parts") or []
        mp = result.get("category_parts") or []
        units = sorted({u for p in gp + mp for u in p.get("units", [])}) or [key]

        def cat_of(parts: list, art_cat: str, u: str) -> tuple[str, dict]:
            for p in parts:
                if u in p.get("units", []):
                    return p.get("category", ""), p.get("category_score") or {}
            return art_cat, {}

        strict = lenient = 0
        gcs_art = gold.get("category_score") or (gold.get("ir") or {}).get("category_score") or {}
        for u in units:
            gc, gsc = cat_of(gp, gold["category"], u)
            gsc = gsc or (gcs_art if gc == gold["category"] else {})
            mc, _ = cat_of(mp, result.get("category", ""), u)
            strict += mc == gc
            lenient += mc == gc or (_gold_amb(gsc) and mc == gsc.get("alt"))
        s["para_category_acc"] = strict / len(units)
        s["para_category_acc_lenient"] = lenient / len(units)
        if gp:
            s["parts_given"] = float(bool(mp))
    if task == "ir":
        if "norm_kinds" in gold:
            s["norm_kind_f1"] = _f1(Counter(gold["norm_kinds"]),
                                    Counter(n.get("kind") for n in result.get("norms") or [] if isinstance(n, dict)))
        gn = ((gold.get("ir") or {}).get("norms")) or []
        if gn:  # per-slot kind accuracy (gold and answer aligned by slot)
            got = {n.get("slot"): n.get("kind") for n in result.get("norms") or [] if isinstance(n, dict)}
            s["slot_kind_acc"] = sum(got.get(n.get("slot")) == n.get("kind") for n in gn) / len(gn)
            full = {n.get("slot"): n for n in result.get("norms") or [] if isinstance(n, dict)}
            top2 = conf_ok = conf_n = amb_ok = amb_n = len_ok = g_amb = 0
            for g in gn:
                r = full.get(g.get("slot")) or {}
                ks = r.get("kind_score") or {}
                ok = r.get("kind") == g.get("kind")
                gks = g.get("kind_score") or {}
                ga = _gold_amb(gks)
                g_amb += ga
                len_ok += ok or (ga and r.get("kind") == gks.get("alt"))
                top2 += ok or ks.get("alt") == g.get("kind")
                if ks.get("ambiguous"):
                    amb_n += 1; amb_ok += ok
                else:
                    conf_n += 1; conf_ok += ok
            for axis, sc_key in (("role", "role_score"), ("addressee_class", None), ("object_class", None),
                                 ("target_class", "target_class_score")):
                pairs = [(g, full.get(g.get("slot")) or {}) for g in gn if g.get(axis)]
                if not pairs:
                    continue
                st = sum(r.get(axis) == g[axis] for g, r in pairs)
                le = sum(bool(r.get(axis) == g[axis] or (sc_key and _gold_amb(g.get(sc_key) or {})
                                                    and r.get(axis) == (g.get(sc_key) or {}).get("alt")))
                         for g, r in pairs)
                t2 = sum(bool(r.get(axis) == g[axis] or (sc_key and (r.get(sc_key) or {}).get("alt") == g[axis])) for g, r in pairs)
                s[f"slot_{axis}_acc"] = st / len(pairs)
                s[f"slot_{axis}_acc_lenient"] = le / len(pairs)
                if sc_key:
                    s[f"slot_{axis}_top2"] = t2 / len(pairs)
            # share of slots whose answer actually names to / obj / tgt (constrained decoding may skip optional fields)
            s["slot_names_present"] = sum(bool(_as_list((full.get(g.get("slot")) or {}).get(a)))
                                          for g in gn for a in ("addressee", "object", "target")) / (3 * len(gn))
            for axis in ("addressee", "object", "target"):  # exact match after normalization, F1 over the norms' names
                gset = Counter(f"{g.get('slot')}|{_norm_name(x)}" for g in gn for x in _as_list(g.get(axis)))
                mset = Counter(f"{n.get('slot')}|{_norm_name(x)}" for n in full.values() for x in _as_list(n.get(axis)))
                if gset:
                    s[f"{axis}_f1"] = _f1(gset, mset)
                    s[f"{axis}_f1_soft"] = _soft_f1(gn, full, axis)
            s["slot_kind_top2"] = top2 / len(gn)
            s["slot_kind_acc_lenient"] = len_ok / len(gn)
            s["slot_kind_gold_ambiguous"] = g_amb / len(gn)
            s["slot_kind_ambiguous"] = amb_n / len(gn)
            if conf_n:
                s["slot_kind_acc_confident"] = conf_ok / conf_n
            if amb_n:
                s["slot_kind_acc_ambiguous"] = amb_ok / amb_n
        if "refs" in gold:
            s["ref_f1"] = _f1(Counter({art_of(x) for x in gold["refs"]} - {key}),
                              Counter({art_of(x) for x in ids_in(result, ("refs",))} - {key}))
    if task == "refcheck" and "broken" in gold:
        got = {d.get("surface"): bool(d.get("broken")) for d in result.get("decisions") or [] if isinstance(d, dict)}
        if gold["broken"]:
            s["broken_acc"] = sum(got.get(k) == v for k, v in gold["broken"].items()) / len(gold["broken"])
    return s


def gold_template(task: str, key: str, result: dict) -> dict:
    """모델 출력으로 미리 채운 정답 틀. 사람이 고친 뒤 labeled=true 로 바꾼다."""
    g: dict[str, Any] = {}
    if task in ("classify", "ir"):
        g["category"] = result.get("category")
    if task == "ir":
        g["norm_kinds"] = sorted(n.get("kind") for n in result.get("norms") or [] if isinstance(n, dict))
        g["refs"] = sorted({art_of(x) for x in ids_in(result, ("refs",))} - {key})
    if task == "refcheck":
        g["broken"] = {d.get("surface"): bool(d.get("broken")) for d in result.get("decisions") or [] if isinstance(d, dict)}
    return {"key": key, "task": task, "labeled": False, "labeler": "", "note": "", "gold": g}
