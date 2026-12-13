#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 5: collect the LLM's Lean drafts into files and compile them (run where Lean is installed).
  out/llm/lean/{law}.jsonl → lean/Lawlean/Gen/{law}.lean → lake env lean
Errors go to out/llm/lean_errors/{law}.json and are fed back to the lean task (repair loop).
Usage: python scripts/05_lean_check.py --out out --lean-root lean --law L011357

[한국어]
5단계: LLM 이 만든 Lean 초안을 파일로 모으고 컴파일 검사 (Lean 이 설치된 머신에서 실행).

  out/llm/lean/{법령uid}.jsonl  →  lean/Lawlean/Gen/{법령uid}.lean  →  lake env lean 으로 검사
  오류는 out/llm/lean_errors/{법령uid}.json 에 저장 → 04_llm_batch 의 lean 작업에 되먹여 수정 (repair loop)

사용:
  python scripts/05_lean_check.py --out out --lean-root lean --law L011357
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

HEADER = "import Lawlean.Core\n\nnamespace Lawlean.{ns}\nopen Lawlean\n\n"
FOOTER = "\nend Lawlean.{ns}\n"


def strip_wrapping(code: str, ns: str) -> str:
    """LLM 이 import/namespace 를 넣었으면 걷어낸다 (헤더는 여기서 통일)."""
    code = re.sub(r"^\s*import .*$", "", code, flags=re.M)
    code = re.sub(rf"^\s*(namespace|end)\s+Lawlean\.{ns}\s*$", "", code, flags=re.M)
    code = re.sub(r"^\s*open Lawlean\s*$", "", code, flags=re.M)
    return code.strip()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--lean-root", required=True, type=Path)
    ap.add_argument("--law", action="append", required=True)
    args = ap.parse_args()
    if not shutil.which("lake"):
        raise SystemExit("lake 없음: elan 으로 Lean 4 설치 후 실행")
    gen = args.lean_root / "Lawlean" / "Gen"
    gen.mkdir(parents=True, exist_ok=True)
    errdir = args.out / "llm" / "lean_errors"
    errdir.mkdir(parents=True, exist_ok=True)

    for law in args.law:
        src = args.out / "llm" / "lean" / f"{law}.jsonl"
        recs = [json.loads(l) for l in src.open(encoding="utf-8")]
        ok = sorted((r for r in recs if r.get("ok")), key=lambda r: r["key"])
        ns = law
        body, prims, missing = [], set(), set()
        for r in ok:
            res = r["result"]
            body.append(f"-- ===== {r['key']} =====\n" + strip_wrapping(res.get("lean_code", ""), ns))
            prims.update(res.get("primitives", []))
            missing.update(res.get("missing_names", []))
        path = gen / f"{law}.lean"
        path.write_text(HEADER.format(ns=ns) + "\n\n".join(body) + FOOTER.format(ns=ns), encoding="utf-8")
        proc = subprocess.run(["lake", "env", "lean", str(path.relative_to(args.lean_root))],
                              cwd=args.lean_root, capture_output=True, text=True)
        errors = []
        for line in (proc.stdout + proc.stderr).splitlines():
            m = re.match(r".*?:(\d+):(\d+): (error|warning): (.*)", line)
            if m:
                errors.append({"line": int(m.group(1)), "col": int(m.group(2)), "level": m.group(3), "msg": m.group(4)})
        (errdir / f"{law}.json").write_text(json.dumps(
            {"file": str(path), "returncode": proc.returncode, "errors": errors,
             "primitives": sorted(prims), "missing_names": sorted(missing)}, ensure_ascii=False, indent=1), encoding="utf-8")
        n_err = sum(e["level"] == "error" for e in errors)
        print(f"{law}: {len(ok)}개 조문, 오류 {n_err}, primitive {len(prims)}, 미해결 이름 {len(missing)}")


if __name__ == "__main__":
    main()
