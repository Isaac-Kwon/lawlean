#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Backfill tgt/obj (direct object, subject matter) for sym answers that were written without them.

13_sym_run answers made before the prompt asked for tgt/obj keep their formulas; only the missing axes are
asked here, one short request per article (slot, unit text, subject/act formulas, rule-detected object), with a
constrained schema. Much cheaper than a rerun: the output is a few words per norm.
The two classes are ranked choices (docs/contracts/ranked.md): the field keeps the first, `<field>_ranked` holds all.
13_sym_run 의 기존 답에 빠진 tgt·obj 만 조문당 짧은 요청으로 채운다 (재실행 불필요).

  LAWLEAN_MODEL=qwen4:35b-a3b python3 scripts/14_sym_axes.py --out out  --workers 8
Writes out/sym_run/<name>/answers_axes.jsonl (resumable; 13's report merges it) and answers_with_axes.jsonl
(answers.jsonl with the axes filled in, for the review page). Usage log: out/sym_run/<name>/runlog/sym_axes_*.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.platform import interrupt, log  # noqa: E402
from lawlean.llm import ranked, runlog  # noqa: E402
from lawlean.nlp.decompose import decompose  # noqa: E402
from lawlean.llm.ollama import Ollama, OllamaError  # noqa: E402
from lawlean.llm.pool import make_client  # noqa: E402
from lawlean.corpus.slots import sentences  # noqa: E402
from lawlean.llm.store import Store  # noqa: E402

OBJ = ["personal_data", "record", "body", "proceeding", "money", "measure", "right", "rule", "act"]
def _ranked(options: list[str]) -> dict:
    return {"type": "array", "minItems": 1, "maxItems": 3, "items": {"type": "object", "required": ["label", "p"],
            "properties": {"label": {"type": "string", "enum": options}, "p": {"type": "number"}}}}


CLASSES = {"tgt_class": OBJ + ["person"], "obj_class": OBJ}
SCHEMA = {"type": "object", "required": ["norms"], "properties": {"norms": {"type": "array", "items": {
    "type": "object", "required": ["slot", "tgt", "tgt_class", "obj", "obj_class"],
    "properties": {"slot": {"type": "string"}, "tgt": {"type": "string"}, "tgt_class": _ranked(CLASSES["tgt_class"]),
                   "obj": {"type": "string"}, "obj_class": _ranked(CLASSES["obj_class"])}}}}}
PROMPT = """## 작업: 규범마다 tgt·obj 채우기
각 규범(슬롯)에 대해
- `tgt` = 행위가 직접 닿는 것 (동사의 목적어, 원문 명사구 20자 이내), `tgt_class` = 아래 class 또는 person (행위가 사람에게 닿을 때)
- `obj` = 이 규범이 규율하는 대상 (법의 정의어가 맞으면 그것: 개인정보, 분쟁조정, 과징금 …), `obj_class` = 아래 class
class: personal_data 개인정보와 하위 유형 · record 문서·계획·방침·신청서·통지 내용·파일 · body 기관·위원회·직위 · proceeding 신청·사건·조정·소송·심의 · money 과징금·배상금·비용 · measure 감독·집행 처분 · right 권리·청구권 자체(동의 포함) · rule 법령·규정·적용 관계 · act 그 밖의 행위 자체
위임 규범의 tgt 는 위임하는 내용.
`tgt_class`·`obj_class` 는 1~3개의 [{"label": class, "p": 확률}] 목록: class 는 위 목록에서만, 중복 없이, p 는 0~1 큰 것부터, 합 1 이하. 둘째·셋째는 원문이 그렇게도 읽힐 때만 (지어내지 않는다).
슬롯 순서대로 하나씩, JSON 한 줄: {"norms":[{"slot":"N1","tgt":"…","tgt_class":[{"label":"record","p":0.9}],"obj":"…","obj_class":[{"label":"personal_data","p":0.8}]}]}

### 규범
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--name", default="latest", help="out/sym_run 아래 디렉터리 (기본: 가장 최근 실행)")
    ap.add_argument("--workers", type=int, help="동시 요청 수"+" (기본: --backends JSON 의 workers, 없으면 8)")
    ap.add_argument("--host"); ap.add_argument("--model"); ap.add_argument("--backend", choices=["ollama", "openai", "openrouter", "anthropic"])
    ap.add_argument("--backends", help="여러 엔드포인트 부하분산 JSON (server/backends.example.json). 기본 LAWLEAN_BACKENDS")
    log.add_args(ap)
    a = ap.parse_args()
    log.setup(a)
    od = runlog.sym_run_dir(a.out, a.name)
    print(f"실행 디렉터리 → {od}", flush=True)
    src = od / "answers.jsonl"
    if not src.exists():
        sys.exit(f"없음: {src} (13_sym_run 먼저)")
    rows = [json.loads(ln) for ln in src.open(encoding="utf-8")]
    acc = {r["key"]: r for r in rows if r.get("ok")}
    dst = od / "answers_axes.jsonl"
    done = {json.loads(ln)["key"] for ln in dst.open(encoding="utf-8")} if dst.exists() else set()
    todo = []
    for k, r in acc.items():
        ns = [n for n in r["answer"].get("norms", []) if isinstance(n, dict) and not n.get("skip")]
        if ns and k not in done and any(not (n.get("tgt") and n.get("obj")) for n in ns):
            todo.append((k, r, ns))
    log.say(1, f"수락 {len(acc)}조문 중 tgt/obj 빠진 조문 {len(todo)} (이미 보충 {len(done)})")
    store = Store(a.out)
    client = make_client(a.host, a.model, backend=a.backend, backends=a.backends)
    a.workers = a.workers or getattr(client, "workers", 0) or 8
    client.ping()
    rl = runlog.start(od / "runlog", "sym_axes", client, a)
    sys_p = (ROOT / "prompts" / "system_base.md").read_text(encoding="utf-8")
    lock = threading.Lock()
    fh = dst.open("a", encoding="utf-8")
    srcs = {}
    for k, r, ns in todo:
        for n in (r.get("part") or {}).get("norms", []):
            srcs[(k, n.get("slot"))] = n.get("src")

    def one(k, r, ns):
        runlog.set_context(law=r["law"], task="sym_axes")
        lines = []
        for n in ns:
            unit = srcs.get((k, n["slot"])) or k
            text = store.unit_text(unit) or ""
            tg = sorted({t for s in sentences(text) for c in decompose(s) for t in c["frame"].get("target") or []})[:6]
            lines.append(f"[{n['slot']}] {unit}: {text[:300]}\n  주체식: {n.get('subject', '')}\n  행위식: {str(n.get('act', ''))[:300]}"
                         + (f"\n  규칙이 찾은 목적어 후보: {', '.join(tg)}" if tg else ""))
        try:
            think = None if "haiku" in str(getattr(client, "model", "") or "") else False      # haiku keeps its own default
            ans, meta = client.chat_json(sys_p, PROMPT + "\n".join(lines), SCHEMA, 0.0, 2, think, None)
        except OllamaError as e:
            log.say(1, f"  {k}: 실패 {e}")
            return False
        if meta.get("finish") in ("length", "max_tokens"):   # cut off: not written, the next run asks again
            log.say(1, f"  {k}: 실패 cut at max_tokens")
            return False
        raw = json.loads(json.dumps(ans))
        want = {n["slot"] for n in ns}
        got = [x for x in ans.get("norms") or [] if isinstance(x, dict) and x.get("slot") in want]
        for x in got:
            x.pop("p_invalid", None)
        bad = [b for x in got for f, options in CLASSES.items() for b in ranked.take_first(x, f, options)]
        if bad:                                       # not an answer: the next run asks again; the raw answer is kept
            log.say(1, f"  {k}: 실패 ranked: {'; '.join(bad[:3])}")
            with lock, (od / "answers_axes_rejected.jsonl").open("a", encoding="utf-8") as rej:
                rej.write(json.dumps({"key": k, "problems": bad, "raw": raw}, ensure_ascii=False) + "\n")
            return False
        row = {"key": k, "norms": got, "raw": raw}
        if any(x.get("p_invalid") for x in got):
            row["p_invalid"] = True
        with lock:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
        return True

    ok = 0
    intr = interrupt.install()
    from lawlean.platform import tui
    dash = tui.start("14 sym_axes", len(todo), client, intr, sub=str(od))
    ex = ThreadPoolExecutor(a.workers)
    futs = [ex.submit(one, *t) for t in todo]
    it = interrupt.completed(futs, intr)
    if not dash.active:
        it = log.track(it, total=len(futs), desc="tgt/obj", unit="조문")
    i = 0
    for f in it:
        i += 1
        try:
            ok += int(bool(f.result()))
        except Exception as e:  # noqa: BLE001
            log.say(1, f"  예외 {e!r}")
        dash.update(i, ok=ok, fail=i - ok)
    interrupt.shutdown(ex, intr)
    dash.stop()
    fh.close()
    rl.finish()
    ax = {}
    for ln in dst.open(encoding="utf-8"):
        r = json.loads(ln)
        for n in r["norms"]:
            ax[(r["key"], n["slot"])] = n
    with (od / "answers_with_axes.jsonl").open("w", encoding="utf-8") as fo:
        for r in rows:
            if r.get("ok"):
                for n in r["answer"].get("norms", []):
                    b = ax.get((r["key"], n.get("slot"))) if isinstance(n, dict) else None
                    if b:
                        for f in ("tgt", "tgt_class", "obj", "obj_class"):
                            n.setdefault(f, b.get(f))
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    log.say(1, f"보충 {ok}/{len(todo)} → {dst}, {od / 'answers_with_axes.jsonl'}")
    interrupt.exit_if_abandoned(intr)


if __name__ == "__main__":
    main()
