#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare sym runs (e.g. qwen vs Claude Haiku on the gold set) on equal terms: every run's answers are
re-validated with the *current* validator/autofix (13_sym_run.py --recheck on a copy, no LLM), then one table:
acceptance, tries, gold agreement (norm kind, skip kind, tgt_class, obj_class), tgt/obj fill, requests,
tokens and cost per article, wall time.
여러 sym 실행을 지금 검사기로 똑같이 재검사해 나란히 비교한다 (LLM 호출 없음).

  python3 scripts/16_sym_compare.py --out out qwen_gold haiku_gold
Writes out/sym_run/compare_<stamp>.md (and prints it). The copies are out/sym_run/<name>__cmp/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def recheck(out: Path, name: str) -> dict:
    src = out / "sym_run" / name
    if not (src / "answers.jsonl").exists():
        sys.exit(f"{src}/answers.jsonl 없음")
    dst = out / "sym_run" / f"{name}__cmp"
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir(parents=True)
    for f in ("answers.jsonl", "plan.tsv", "answers_axes.jsonl"):
        if (src / f).exists():
            shutil.copy(src / f, dst / f)
    n = sum(1 for _ in (src / "plan.tsv").open(encoding="utf-8")) - 1 if (src / "plan.tsv").exists() else 0
    env = dict(os.environ, LAWLEAN_BACKEND="ollama", LAWLEAN_TUI="0")   # recheck makes no requests
    cmd = [sys.executable, str(ROOT / "scripts" / "13_sym_run.py"), "--out", str(out), "--name", dst.name, "--recheck", "-q"]
    if n:
        cmd += ["--max-articles", str(n)]
    p = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if p.returncode != 0 or not (dst / "report.json").exists():
        sys.exit(f"재검사 실패 {name}:\n{p.stderr[-2000:]}")
    rep = json.loads((dst / "report.json").read_text(encoding="utf-8"))
    # usage from the original run's runlog (all runs of that directory)
    us = {}
    sp = src / "runlog" / "sym_summary.json"
    if sp.exists():
        us = json.loads(sp.read_text(encoding="utf-8")).get("total", {})
    # model actually used, per the answers
    models = {}
    for ln in (src / "answers.jsonl").open(encoding="utf-8"):
        r = json.loads(ln)
        if r.get("model"):
            models[r["model"]] = models.get(r["model"], 0) + 1
    rep["usage"] = us
    rep["models_seen"] = models
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("runs", nargs="+", help="out/sym_run/ 아래 실행 이름들")
    a = ap.parse_args()
    reps = [(n, recheck(a.out, n)) for n in a.runs]

    def g(r, k):
        return r["gold"].get(k, 0)

    rows = [
        ("모델", lambda r: ", ".join(r["models_seen"]) or r["model"]),
        ("수락 (지금 검사기)", lambda r: f"{r['accepted']}/{r['finals']} ({r['accepted'] / max(1, r['finals']):.0%})"),
        ("시도별 수락", lambda r: ", ".join(f"{k}회 {v}" for k, v in sorted(r["tries"].items()))),
        ("정답지 조문 수", lambda r: str(g(r, "articles"))),
        ("슬롯 정렬", lambda r: f"{g(r, 'slots_aligned'):.2f}"),
        ("규범 kind", lambda r: f"{g(r, 'norm_kind'):.2f} (n={g(r, 'norms')})"),
        ("skip 종류", lambda r: f"{g(r, 'skip_kind'):.2f} (n={g(r, 'skips')})"),
        ("tgt_class", lambda r: f"{g(r, 'tgt_class'):.2f} (n={g(r, 'tgt_n')})"),
        ("obj_class", lambda r: f"{g(r, 'obj_class'):.2f} (n={g(r, 'obj_n')})"),
        ("tgt / obj 채움", lambda r: f"{r['fill_tgt']:.0%} / {r['fill_obj']:.0%}"),
        ("자동 보정", lambda r: ", ".join(f"{k} {v}" for k, v in r["autofix"].items()) or "-"),
        ("요청 수", lambda r: str(r["usage"].get("requests") or r["requests"])),
        ("입력 토큰/조문", lambda r: f"{(r['usage'].get('prompt_tokens') or 0) / max(1, r['finals']):,.0f}"
                                     f" (캐시 {(r['usage'].get('cached_prompt_tokens') or 0) / max(1, r['finals']):,.0f})"),
        ("출력 토큰/조문", lambda r: f"{(r['usage'].get('output_tokens') or 0) / max(1, r['finals']):,.0f}"),
        ("비용", lambda r: f"${r['usage'].get('cost_usd') or 0:.4f} (조문당 ${(r['usage'].get('cost_usd') or 0) / max(1, r['finals']):.5f})"),
        ("벽시계 시간", lambda r: f"{(r['usage'].get('wall_sec') or 0) / 60:.1f}분"),
        ("평균 지연/요청", lambda r: f"{r['avg_sec']:.0f}초"),
    ]
    md = [f"# sym 실행 비교 ({dt.datetime.now():%Y-%m-%d %H:%M})", "",
          "모든 실행의 답을 지금 코드의 검사기·자동 보정으로 다시 검사한 결과 (LLM 호출 없음).", "",
          "| 항목 | " + " | ".join(n for n, _ in reps) + " |", "|---|" + "---|" * len(reps)]
    for label, fn in rows:
        md.append(f"| {label} | " + " | ".join(fn(r) for _, r in reps) + " |")
    text = "\n".join(md) + "\n"
    p = a.out / "sym_run" / f"compare_{dt.datetime.now():%Y%m%d_%H%M%S}.md"
    p.write_text(text, encoding="utf-8")
    print(text)
    print(f"→ {p}", file=sys.stderr)


if __name__ == "__main__":
    main()
