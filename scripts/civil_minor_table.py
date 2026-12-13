#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Decision table of the Lean model of 민법 minors' acts and the right of rescission (L7.1).

  python scripts/civil_minor_table.py [--out <workspace>/out/runs] [--to DIR] [--no-tui]

Builds lean/Lawlean/Civil/MinorTable.lean with lake and runs it. The run directory holds
  table.json     every reachable situation (answers to the questions in order, null = skipped) and its decision
                 (outcome, trace of rules), from the whole finite fact space of lean/Lawlean/Civil/Minor.lean;
  facts.json     each question: id, plain Korean and English wording, article, answers, and the condition under which
                 it is relevant (a page that walks the table needs no legal logic of its own); the rules of the traces;
  articles.json  the text of the articles the model uses, from the pinned corpus (read only);
  manifest.json  inputs with hashes, code commit, parameters.
The Lean program checks the relevance conditions against the decision function before writing and fails if they
disagree. Findings of the model are readings of the text, not errors of the law. Output is byte-identical on a rerun.
Terminal view: plain lines (this stage has no live dashboard); --no-tui is accepted for uniformity.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.llmops import runs  # noqa: E402
from lawlean.platform import log  # noqa: E402

LEAN = ROOT / "lean"
LEAN_FILES = ["Lawlean/Civil/Minor.lean", "Lawlean/Civil/MinorFacts.lean", "Lawlean/Civil/MinorTable.lean"]
ARTICLES = ["제4조", "제5조", "제6조", "제7조", "제8조", "제17조", "제140조", "제141조", "제143조", "제144조",
            "제145조", "제146조", "제826조의2"]
LAW_FILE = Path("data") / "legalize-kr" / "kr" / "민법" / "법률.md"
PIN_DATE = "2026-03-17"


def find_lake() -> str:
    exe = shutil.which("lake")
    if exe:
        return exe
    for p in (Path.home() / ".elan" / "bin" / "lake.exe", Path.home() / ".elan" / "bin" / "lake"):
        if p.is_file():
            return str(p)
    raise SystemExit("lake not found (install Lean via elan)")


def read_articles(law: Path) -> dict:
    """Heading `##### 제N조 (title)` and the text up to the next heading, for the articles the model uses."""
    text = law.read_text(encoding="utf-8")
    out: dict[str, dict] = {}
    for m in re.finditer(r"^##### (제\d+조(?:의\d+)?) \(([^)]*)\)\n(.*?)(?=^#{1,6} |\Z)", text, re.S | re.M):
        if m.group(1) in ARTICLES:
            out[m.group(1)] = {"title": m.group(2), "text": m.group(3).strip()}
    missing = [a for a in ARTICLES if a not in out]
    if missing:
        raise SystemExit(f"articles not found in {law}: {', '.join(missing)}")
    if "19세" not in out["제4조"]["text"]:
        raise SystemExit("제4조 at the pin does not state 19세")
    return {a: out[a] for a in ARTICLES}


def main(argv: list[str] | None = None) -> int:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ws / "out" / "runs", help="directory of run directories")
    ap.add_argument("--to", type=Path, help="write into this directory instead of a new run directory")
    ap.add_argument("--corpus", type=Path, default=ws / "data" / "legalize-kr", help="pinned legalize-kr checkout (read only)")
    log.add_args(ap)
    args = ap.parse_args(argv)
    log.setup(args)
    lake = find_lake()
    law = args.corpus / "kr" / "민법" / "법률.md"
    if not law.is_file():
        print(f"missing {law}", file=sys.stderr)
        return 2
    articles = read_articles(law)
    to = args.to or runs.new_run_dir(args.out, "civil_minor_table")
    to.mkdir(parents=True, exist_ok=True)
    log.say(1, "building the Lean model")
    r = subprocess.run([lake, "build", "Lawlean.Civil.MinorTable"], cwd=LEAN, capture_output=True, text=True,
                       encoding="utf-8")
    if r.returncode:
        print(r.stdout + r.stderr, file=sys.stderr)
        return 1
    log.say(1, "enumerating the fact space and checking the relevance conditions")
    r = subprocess.run([lake, "env", "lean", "--run", "Lawlean/Civil/MinorTable.lean", str(to)], cwd=LEAN,
                       capture_output=True, text=True, encoding="utf-8")
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)
        return 1
    (to / "articles.json").write_text(
        json.dumps({"schema": "lawlean.civil-minor-articles/v1", "law": "민법", "promulgated": PIN_DATE,
                    "articles": articles}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    table = json.loads((to / "table.json").read_text(encoding="utf-8"))
    inputs = [{"file": f"lean/{f}", "sha256": runs.sha256(LEAN / f)} for f in LEAN_FILES]
    inputs.append({"file": LAW_FILE.as_posix(), "sha256": runs.sha256(law), "note": "민법 법률.md at the corpus pin"})
    outputs = [to / n for n in ("table.json", "facts.json", "articles.json")]
    runs.write_manifest(to, "civil_minor_table", params={
        "command": "python scripts/civil_minor_table.py", "rows": len(table["rows"]),
        "decisions": len(table["decisions"]), "interpretive_parameters": table["params"]},
        inputs=inputs, outputs=outputs)
    print(to)
    return 0


if __name__ == "__main__":
    sys.exit(main())
