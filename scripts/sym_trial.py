#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# WIP (2026-12-10): rule-derived skeleton (delegation/sanction/deeming routing) not wired yet; see scripts/08_term_clusters.py first.
"""Can a local model write the symbolic IR (sym/SPEC.md)? Trial on a few articles, with parser feedback.

For each article (in order): send prompts/task_sym.md with the lexicon so far (base PIPA lexicon + symbols
earlier articles added) → parse with lawlean/lean/symir.py → on error, re-ask with the error and the previous answer
(up to --retries) → keep the accepted answer and add its new symbols to the lexicon. At the end, write
one Lean file for all accepted articles and a report.

  python3 scripts/sym_trial.py --out out --n 12                      # 12 PIPA gold articles, spread
  python3 scripts/sym_trial.py --out out --articles A15,A17,A34,A64_2,A75
  cd lean && lake env lean ../out/sym/<stamp>/SymTrial.lean          # compile the result

Writes out/sym/<stamp>/: answers.jsonl (every try with its error), SymTrial.json (merged sym doc),
SymTrial.lean, report.md, sym_<stamp>.log.
기호 IR 을 로컬 모델이 쓸 수 있는지, 파서 오류를 되돌려 주며 몇 조문으로 시험한다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import log  # noqa: E402
from lawlean.corpus import slots as slots_mod  # noqa: E402
from lawlean.llm.ollama import Ollama, OllamaError, ctx_bucket, est_tokens  # noqa: E402
from lawlean.llm.pool import make_client  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402
from lawlean.lean.symir import (check_alts, cap_of_penalties, check_penalties, CORE_ROLES, Parser, SymError,  # noqa: E402
                                 to_lean)

_spec = importlib.util.spec_from_file_location("batch", ROOT / "scripts" / "04_llm_batch.py")
batch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(batch)  # type: ignore[union-attr]

OBJ_CLASSES = ("personal_data", "record", "body", "proceeding", "money", "measure", "right", "rule", "act")
TGT_CLASSES = OBJ_CLASSES + ("person",)
SKIP_KINDS = {"delegation", "sanction", "deeming", "definition", "mutatis"}
EXAMPLE_PREFIX = "예제_"      # every invented name of prompts/task_sym.md starts with it: no statute uses it


def lexicon_text(vocab: list[dict]) -> str:
    lines = [f"- {r}({n}): 공통 역할 — 사건 e 와 개체" for r, n in CORE_ROLES.items()]
    for v in vocab:
        tag = {"def": "정의", "prim": "", "delegated": "위임", "ot": "불확정", "timely": "시간", "measure": "수량",
               "ext": "타법"}.get(v["kind"], v["kind"])
        g = v.get("gloss") or v.get("what") or v.get("phrase") or ""
        lines.append(f"- {v['name']}({v['arity']}){(' [' + tag + ']') if tag else ''}: {g[:60]} {v.get('src', '')}".rstrip())
    return "\n".join(lines)


def check(ans: dict, art_uid: str, slots: list[dict], vocab: list[dict], law: str, accepted: dict,
          require_axes: bool = True) -> tuple[dict, list[str]]:
    """Merge one article answer into a sym doc and run the emitter. Returns (doc, errors)."""
    errs: list[str] = []
    if EXAMPLE_PREFIX in json.dumps(ans, ensure_ascii=False):
        errs.append(f"'{EXAMPLE_PREFIX}' 로 시작하는 이름은 지시문의 형식 예시다 — 조문에 나오는 말로 바꿀 것")
    short = art_uid.split(".", 1)[1]
    known = {v["name"] for v in vocab} | set(CORE_ROLES)
    new_vocab = []
    for v in ans.get("vocab") or []:
        if isinstance(v, dict) and isinstance(v.get("arity"), str):   # "2" or a variable list "(e,x,d)" → count
            a = v["arity"].strip()
            v["arity"] = int(a) if a.isdigit() else len([x for x in a.strip("()").split(",") if x.strip()]) if a.startswith("(") else a
        if not isinstance(v, dict) or not v.get("name") or not isinstance(v.get("arity"), int):
            errs.append(f"vocab 항목 형식 오류: {json.dumps(v, ensure_ascii=False)[:80]} (name, arity 정수, kind 필요)")
            continue
        if any(v["name"] == w["name"] and v.get("arity") == w.get("arity") for w in new_vocab):
            continue                       # the same entry twice in one answer → keep one
        if v["name"] in known:
            errs.append(f"vocab '{v['name']}' 는 이미 어휘 목록에 있다 — 다시 선언하지 말고 그대로 쓸 것")
            continue
        if v.get("kind") not in ("prim", "def", "delegated", "ot", "timely", "measure", "ext"):
            errs.append(f"vocab '{v['name']}' kind={v.get('kind')!r} 는 허용되지 않음")
            continue
        if v["kind"] == "def" and (not v.get("def") or not isinstance(v.get("params"), list)):
            errs.append(f"vocab '{v['name']}' kind=def 는 params 와 def 식이 필요")
            continue
        known.add(v["name"])
        new_vocab.append(v)
    norms = [n for n in ans.get("norms") or [] if isinstance(n, dict)]
    want = [s["slot"] for s in slots]
    got = [n.get("slot") for n in norms]
    if got != want:
        errs.append(f"norms 의 slot 이 {want} 이어야 하는데 {got}")
    doc_norms = []
    for n in norms:
        if not n.get("skip") and n.get("kind") in SKIP_KINDS:
            n["skip"] = n["kind"]          # deeming/sanction/… filed as a norm → treat as skipped (counted in _autoskip)
            n["_autoskip"] = True
        if n.get("skip"):
            continue
        miss = [f for f in ("kind", "subject", "cond", "act") if not n.get(f)] + \
            ([] if isinstance(n.get("vars"), list) else ["vars"])      # vars [] is fine (formulas bind their own)
        if miss:
            errs.append(f"{n.get('slot')}: {', '.join(miss)} 없음 (위임·벌칙 등이면 skip 으로 표시)")
            continue
        bad_ax = [f for f in ("tgt", "obj") if not n.get(f)] + \
            [f for f, ok in (("tgt_class", TGT_CLASSES), ("obj_class", OBJ_CLASSES)) if n.get(f) not in ok]
        if bad_ax and require_axes:
            errs.append(f"{n.get('slot')}: {', '.join(bad_ax)} 없음/허용 밖 (tgt·obj 는 원문 명사구, class 는 목록 값)")
            continue
        if n["kind"] in SKIP_KINDS:
            errs.append(f"{n.get('slot')}: kind={n['kind']} 는 norms 가 아니라 skip + vocab/sanctions/deemings 로")
            continue
        if not isinstance(n.get("slot"), str) or not n["slot"]:
            errs.append(f"slot 이 없는 norm: {json.dumps(n, ensure_ascii=False)[:80]} (모든 norm 에 slot 필요)")
            continue
        unit = next((s.get("unit") for s in slots if s.get("slot") == n["slot"]), art_uid)
        doc_norms.append(dict(n, id=f"{short}.{n['slot']}", src=unit or art_uid))
    for n in norms:                        # other readings: a bad one is dropped, it never rejects the answer
        if "alts" in n:
            unit = next((s.get("unit") for s in slots if s.get("slot") == n.get("slot")), art_uid)
            n["alts"], n["_alt_problems"] = check_alts(dict(n, id=f"{short}.{n.get('slot')}", src=unit or art_uid),
                                                       vocab + new_vocab, law)
    doc_norms = [dict(d, **{k: n[k] for k in ("alts", "_alt_problems") if k in n}) if "alts" in n else d
                 for d, n in ((d, next((n for n in norms if n.get("slot") == d.get("slot")), {})) for d in doc_norms)]
    doc = {"law": law, "vocab": vocab + new_vocab,
           "norms": list(accepted["norms"]) + doc_norms,
           "sanctions": list(accepted["sanctions"]) + [dict(s, src=s.get("src") or art_uid) for s in ans.get("sanctions") or [] if isinstance(s, dict)],
           "deemings": list(accepted["deemings"]) + [dict(d, src=d.get("src") or art_uid) for d in ans.get("deemings") or [] if isinstance(d, dict)]}
    declared = {v["name"]: v for v in vocab + new_vocab}
    levies = []
    for s in [s for s in doc["sanctions"] if any(k in s for k in ("levy", "penalties", "aggravate"))]:    # sym/p6, p9
        errs += check_penalties(s)
        if "levy" in s:                              # how a fine named elsewhere is levied: not a sanction for Lean
            doc["sanctions"].remove(s)
            levies.append(s)
        else:
            s["cap"] = cap_of_penalties(s, declared) if isinstance(s.get("penalties"), list) else []
    if levies:
        doc["levies"] = levies
    for coll, req in (("sanctions", ("id", "sort", "imposer", "subject", "trigger", "cap")), ("deemings", ("id", "as", "who", "scope"))):
        for s in doc[coll]:
            miss = [f for f in req if f not in s]
            if miss:
                errs.append(f"{coll} {s.get('id')}: {', '.join(miss).replace('cap', 'cap(sym/p6: penalties 또는 levy)')} 없음")
            s.setdefault("mandatory", True)
    if not errs:
        try:
            to_lean(doc, allow_dangling=True, autofix=True)
        except (SymError, KeyError, TypeError, ValueError) as e:
            errs.append(f"식 오류: {e}")
    return dict(doc, _new_vocab=new_vocab, _norms=doc_norms), errs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--law", default="개인정보 보호법")
    ap.add_argument("--articles", default="", help="조문 목록 (A15,A34,…). 없으면 정답지의 이 법 조문에서 --n 개")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--retries", type=int, default=2, help="파서 오류 시 다시 묻는 횟수")
    ap.add_argument("--lexicon", type=Path, default=ROOT / "sym" / "examples" / "L011357.sym.json",
                    help="시작 어휘 (sym 파일의 vocab)")
    ap.add_argument("--think", choices=["on", "off"], default="off")
    ap.add_argument("--host"); ap.add_argument("--model"); ap.add_argument("--backend", choices=["ollama", "openai", "openrouter", "anthropic"])
    ap.add_argument("--backends", help="여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    od = args.out / "sym" / stamp
    od.mkdir(parents=True, exist_ok=True)
    log.tee_to(od / f"sym_{stamp}.log")
    print(f"log → {od / f'sym_{stamp}.log'}", file=sys.stderr, flush=True)

    client = make_client(args.host, args.model, backend=args.backend, backends=args.backends)
    try:
        client.ping()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"연결 실패 {client.host}: {e!r}")
    store = Store(args.out)
    law = batch.resolve_laws(store, [args.law])[0]
    store.filter = {law}
    arts = dict(store.articles(law))
    if args.articles:
        keys = [f"{law}.{a.strip()}" for a in args.articles.split(",") if a.strip()]
    else:
        gold = [json.loads(ln)["key"] for ln in (ROOT / "gold" / "ir.jsonl").open(encoding="utf-8")]
        pool = [k for k in gold if k.startswith(law + ".") and k in arts]
        step = max(1, len(pool) / max(1, args.n))
        keys = [pool[int(i * step)] for i in range(min(args.n, len(pool)))]
    keys = [k for k in keys if k in arts]
    log.say(1, f"모델 {client.model} · 조문 {len(keys)}개: {', '.join(k.split('.', 1)[1] for k in keys)}")

    base = json.loads(args.lexicon.read_text(encoding="utf-8"))
    vocab: list[dict] = list(base["vocab"]) if base.get("law") == law.lstrip("L").join(["L", ""]) or True else []
    system = (batch.PROMPTS / "system_base.md").read_text(encoding="utf-8")
    tmpl = (batch.PROMPTS / "task_sym.md").read_text(encoding="utf-8")
    accepted = {"norms": [], "sanctions": [], "deemings": []}
    stats = []
    fh = (od / "answers.jsonl").open("w", encoding="utf-8")
    for key in keys:
        art = arts[key]
        sl = slots_mod.article_slots(store.base(law), art)
        packet = store.article_packet(law, key, art) + "\n" + slots_mod.render(sl)
        user = tmpl.replace("{lexicon}", lexicon_text(vocab)).replace("{packet}", packet)
        ctx = ctx_bucket(est_tokens(system + user) + 6000)
        note, row, t0 = "", {"key": key, "tries": 0, "ok": False, "errors": []}, time.time()
        for attempt in range(args.retries + 1):
            row["tries"] = attempt + 1
            try:
                ans, meta = client.chat_json(system, user + note, None, 0.0, 1, args.think == "on", ctx)
            except OllamaError as e:
                row["errors"].append(f"요청 실패: {e}")
                break
            doc, errs = check(ans, key, sl, vocab, law, accepted)
            fh.write(json.dumps({"key": key, "try": attempt + 1, "answer": ans, "errors": errs, "meta": meta},
                                ensure_ascii=False) + "\n"); fh.flush()
            row["out_tok"] = row.get("out_tok", 0) + (meta.get("output_tokens") or 0)
            if not errs:
                row["ok"] = True
                vocab += doc["_new_vocab"]
                accepted["norms"] += doc["_norms"]
                accepted["sanctions"] = doc["sanctions"]
                accepted["deemings"] = doc["deemings"]
                row["new_vocab"] = len(doc["_new_vocab"])
                row["norms"] = len(doc["_norms"])
                break
            row["errors"].append(errs)
            note = ("\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " + "\n- ".join(errs[:12]) +
                    "\n[이전 답]\n" + json.dumps(ans, ensure_ascii=False)[:6000])
        row["sec"] = round(time.time() - t0, 1)
        stats.append(row)
        log.say(1, f"  {key}: {'OK' if row['ok'] else 'FAIL'} (시도 {row['tries']}, {row['sec']}s"
                   + (f", 새 기호 {row.get('new_vocab')}, 규범 {row.get('norms')}" if row["ok"] else "")
                   + (f", 마지막 오류: {row['errors'][-1][:2] if row['errors'] else ''}" if not row["ok"] else "") + ")")
    fh.close()

    doc = {"law": law, "name": f"sym trial ({client.model})", "vocab": vocab, **accepted}
    (od / "SymTrial.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    text, st = to_lean(doc, allow_dangling=True, autofix=True)
    text = text.replace("namespace Lawlean.Sym.L", "namespace Lawlean.SymTrial.L").replace("end Lawlean.Sym.L", "end Lawlean.SymTrial.L")
    (od / "SymTrial.lean").write_text(text, encoding="utf-8")

    ok = [r for r in stats if r["ok"]]
    first = [r for r in ok if r["tries"] == 1]
    base_n = len(base["vocab"])
    md = [f"# sym trial {stamp}", "", f"- model `{client.model}`, think {args.think}, law {law}, articles {len(stats)}", "",
          f"- accepted: **{len(ok)}/{len(stats)}** (first try {len(first)}, after retry {len(ok) - len(first)})",
          f"- norms formalized: {sum(r.get('norms', 0) for r in ok)}, sanctions {len(accepted['sanctions'])}, deemings {len(accepted['deemings'])}",
          f"- vocabulary: base {base_n} → {len(vocab)} (new {len(vocab) - base_n}); symbols used {st['symbols_used']}, shared by ≥2 {st['shared_by_2plus']}",
          f"- output tokens avg {round(sum(r.get('out_tok', 0) for r in stats) / max(1, len(stats)))}, sec avg {round(sum(r['sec'] for r in stats) / max(1, len(stats)), 1)}",
          f"- Lean: `{od / 'SymTrial.lean'}` → `cd lean && lake env lean {(od / 'SymTrial.lean').resolve()}`", "",
          "| article | ok | tries | new symbols | norms | sec | last error |", "|---|---|---|---|---|---|---|"]
    for r in stats:
        le = "; ".join(r["errors"][-1])[:120] if r["errors"] and not r["ok"] else ""
        md.append(f"| {r['key']} | {'✓' if r['ok'] else '✗'} | {r['tries']} | {r.get('new_vocab', '')} | {r.get('norms', '')} | {r['sec']} | {le} |")
    (od / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nreport → {od / 'report.md'}", file=sys.stderr)


if __name__ == "__main__":
    main()
