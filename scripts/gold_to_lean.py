#!/usr/bin/env python3
"""Deterministic IR → Lean mapping (no LLM), to test what the IR/gold fields actually supply.

Every free-text slot (subject, condition, action, exception) becomes an `opaque` Pred named after its
text; identical texts share one Pred. condition_logic / exceptions / time / refs are mapped structurally.
The v3 axes (role, to_class, obj_class, tgt_class) carry no semantics in Core.lean: they go into the
doc comment only. Kinds outside Core.Modality are routed to Delegated / Sanction / a definitional def,
or left as TODO (mutatis = 준용).

  python3 scripts/gold_to_lean.py --gold gold/ir.jsonl --keys L011357.A34,L011357.A64_2 \
      --out lean/Lawlean/Examples/GoldMap.lean --stats
  python3 scripts/gold_to_lean.py --sym sym/examples/L011357.sym.json --out lean/Lawlean/Examples/SymPIPA.lean --stats
"""
import argparse, hashlib, json, re, sys
from collections import Counter

MODAL = {"obligation", "prohibition", "permission", "power", "right", "deeming", "presumption",
         "constitutive", "declaration"}


def ident(text):
    t = re.sub(r"[\s«»\.]+", "", text or "") or "빈칸"
    if len(t) > 32:
        t = t[:32] + "_" + hashlib.sha1(text.encode()).hexdigest()[:6]
    return f"«{t}»"


def lean_str(s):
    return json.dumps(s or "", ensure_ascii=False)


class Mapper:
    def __init__(self):
        self.preds = {}            # ident -> source text
        self.stats = Counter()

    def pred(self, text):
        i = ident(text)
        self.preds.setdefault(i, text)
        self.stats["pred_uses"] += 1
        return i

    def cond(self, n):
        cs = n.get("conditions") or []
        if not cs:
            return "fun _ _ => True"
        ids = {c.get("id", f"c{k+1}"): self.pred(c["text"]) for k, c in enumerate(cs)}
        logic = n.get("condition_logic") or ""
        if len(cs) > 1 and not logic:
            self.stats["multi_cond_no_logic"] += 1
            logic = " ∧ ".join(ids)            # 기본값: 모두 성립
        if not logic:
            logic = next(iter(ids))
        body = logic
        for cid, p in sorted(ids.items(), key=lambda kv: -len(kv[0])):
            body = re.sub(rf"\b{cid}\b", f"{p} w x", body)
        if re.search(r"\bc\d+\b", body):
            self.stats["logic_unresolved"] += 1
        body = body.replace("&", "∧").replace("|", "∨").replace("!", "¬ ")
        return f"fun w x => {body}"

    def norm(self, n, out):
        k, src = n["kind"], n.get("source") or n["slot"]
        name = src.split(".", 1)[1] + "." + n["slot"] if "." in src else n["slot"]
        doc = (f"/-- {src} {n['slot']} · role={n.get('role')} · to_class={n.get('addressee_class')}"
               f" · obj={n.get('object')}({n.get('object_class')}) · tgt={n.get('target')}({n.get('target_class')})"
               f"\n    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/")
        self.stats[f"kind:{k}"] += 1
        if k == "delegation":
            out += [doc, f"def {name} : Delegated Pred :=",
                    f"  {{ src := {lean_str(src)}, instrument := {lean_str(n['subject']['text'])}, what := {lean_str(n['action']['text'])} }}", ""]
            self.stats["routed"] += 1
            return
        if k == "sanction":
            viol = [r for r in n.get("refs") or [] if r.startswith("L")]
            out += [doc, f"def {name} : Sanction :=",
                    f"  {{ src := {lean_str(src)}, penalty := {lean_str(n['action']['text'])},",
                    f"    forViolationOf := [{', '.join(lean_str(r) for r in viol)}] }}",
                    f"-- 조건 {len(n.get('conditions') or [])}개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음", ""]
            self.stats["routed"] += 1
            return
        if k not in MODAL:  # no declaration follows: a doc comment here would not parse
            out += ["/-" + doc[3:], f"-- TODO kind={k}: Core.lean 에 대응 구조 없음 (원문: {n['action']['text'][:60]})", ""]
            self.stats["unmapped"] += 1
            return
        subj = self.pred(n["subject"]["text"])
        act = self.pred(n["action"]["text"])
        if n.get("time"):
            act = f"fun w x => {act} w x ∧ OT.timely {lean_str(n['time'])} {lean_str(src)} {lean_str(n['action']['text'][:30])} w x"
            self.stats["time_as_OT"] += 1
        exc = [self.pred(e["text"]) for e in n.get("exceptions") or []]
        excl = " ∨ ".join(f"{e} w x" for e in exc)
        lines = [doc, f"def {name} : Norm :=",
                 f"  {{ src := {lean_str(src)}",
                 f"    kind := .{k}",
                 f"    subject := {subj}",
                 f"    cond := {self.cond(n)}",
                 f"    act := {act}"]
        if exc:
            lines.append(f"    exc := fun w x => {excl}")
        refs = [r for r in n.get("refs") or [] if r.startswith("L")]
        if n.get("overrides"):
            lines.append(f"    overrides := [{', '.join(lean_str(r) for r in n['overrides'])}]")
        lines[-1] += " }"
        out += lines + ([f"-- refs (의미 연결 없음): {', '.join(refs)}"] if refs else []) + [""]
        self.stats["norm"] += 1

    def definition(self, d, out):
        name = ident(d["term"])
        parts = [self.pred(x) for x in d.get("differentia") or []]
        genus = self.pred(d.get("genus") or "")
        op = " ∨ " if d.get("logic") == "∨" else " ∧ "
        body = f"{genus} w x ∧ ({op.join(p + ' w x' for p in parts) or 'True'})"
        out += [f"/-- 정의 {d.get('source')}: {d['term']} -/", f"def {name} : Pred := fun w x => {body}", ""]
        self.stats["definition"] += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gold", default="gold/ir.jsonl")
    ap.add_argument("--keys", default="", help="쉼표로 구분한 조문 키 (없으면 전부)")
    ap.add_argument("--out", default="")
    ap.add_argument("--ns", default="Lawlean.GoldMap")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--sym", default="", help="symbolic IR file (sym/SPEC.md) instead of gold IR: shared, typed predicates")
    a = ap.parse_args()
    if a.sym:
        sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
        from lawlean.symir import to_lean
        text, st = to_lean(json.load(open(a.sym, encoding="utf-8")))
        open(a.out, "w", encoding="utf-8").write(text) if a.out else sys.stdout.write(text)
        if a.stats:
            print(json.dumps(st, ensure_ascii=False, indent=1), file=sys.stderr)
        return
    want = set(filter(None, a.keys.split(",")))
    m, body = Mapper(), []
    for line in open(a.gold, encoding="utf-8"):
        r = json.loads(line)
        if want and r["key"] not in want:
            continue
        ir = r["gold"]["ir"]
        body.append(f"/-! ## {r['key']} -/")
        for d in ir.get("definitions") or []:
            m.definition(d, body)
        for n in ir["norms"]:
            m.norm(n, body)
    head = ["import Lawlean.Core", "", "set_option linter.unusedVariables false", "", "/-! 자동 생성: scripts/gold_to_lean.py (gold IR → Lean, LLM 없음). 생성 후 lake build 로 확인. -/", "",
            f"namespace {a.ns}", "open Lawlean", "", "/-! ## primitives (원문 구절 그대로, 사람 검토 대상) -/"]
    head += [f"opaque {i} : Pred  -- {t[:70]}" for i, t in m.preds.items()] + [""]
    text = "\n".join(head + body + [f"end {a.ns}", ""])
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    else:
        sys.stdout.write(text)
    if a.stats:
        s = m.stats
        s["opaque_preds"] = len(m.preds)
        print(json.dumps(dict(sorted(s.items())), ensure_ascii=False, indent=1), file=sys.stderr)


if __name__ == "__main__":
    main()
