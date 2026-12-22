#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Writes fixtures/interp/{data,lean}: a small interpretation export (interp-export.md) in the layout that the data site and
the Lean site serve it in.

Nothing in the output is written by hand. A few tiny invented runs (a free-conversion run, a study run and a haiku
`sym_run` tag with a raw message batch and a file big enough to be split) are given to `scripts/interp_export.py write`
of lawlean; the files it writes are the fixture. Afterwards the blobs of `.lean` files are moved into the Lean tree and
the two small files the viewer reads besides (`export.json`) are added, as the data repository's merge step does.
Re-run it when the interpretation export format changes:

    PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 py app/data/scripts/make-interp-fixtures.py [--src <lawlean checkout>]

--src is the checkout whose `scripts/interp_export.py` is used (default: this one).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "fixtures" / "interp"

FREE_RUN = "20261201-100000-f6_noharness-aa01"
STUDY_RUN = "20261201-120000-modal_label-cc03"


def runs(root: Path, sym: Path) -> None:
    def put(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    free = root / FREE_RUN
    put(free / "manifest.json", json.dumps({
        "schema": "lawlean.run/v1", "run_id": FREE_RUN, "stage": {"id": "f6_noharness"}, "status": "complete",
        "model": "claude-fable-5-2", "created_at": "2026-12-01T10:00:00", "params": {"code": "civil"}}))
    put(free / "lean" / "Civil.lean", "import Lawlean.Core\n\n/-- Article 1 (test fixture). -/\ndef civil_a1 : Prop := True\n")
    put(free / "NOTES.md", "# NOTES\n\nFree conversion of the civil code (test fixture).\n")
    put(free / "coverage.tsv", "article\tcovered\nA1\t1\nA2\t0\n")

    study = root / STUDY_RUN
    put(study / "manifest.json", json.dumps({
        "schema": "lawlean.run/v1", "run_id": STUDY_RUN, "stage": {"id": "modal_label"}, "status": "complete",
        "model": "claude-fable-5-2 (agent)", "created_at": "2026-12-01T12:00:00"}))
    put(study / "labels.jsonl", '{"id":"L000001.A1","label":"may"}\n{"id":"L000001.A2","label":"must"}\n')
    put(study / "summary.md", "# Summary\n\n2 labels (test fixture).\n")

    tag = sym / "haiku_demo"
    put(tag / "answers.jsonl", "".join(json.dumps({"law": f"L00000{i % 2 + 1}", "unit": f"A{i}", "pad": "x" * 60}) + "\n" for i in range(6)))
    put(tag / "lean" / "L000001.lean", "def a1 : Prop := True\n")
    put(tag / "lean" / "L000001.json", '{"law":"L000001","decls":1}\n')
    put(tag / "report.json", '{"model":"claude-haiku-5-5"}\n')
    put(tag / "batches" / "b1.jsonl", '{"custom_id":"x","result":"raw message batch"}\n')


def corpus(repo: Path, src: Path) -> None:
    """A corpus checkout with the six codes' front matter only; civil takes the uid of the main fixtures' law (L011357)."""
    sys.path.insert(0, str(src))
    from lawlean.codes import units
    for i, (name, rel) in enumerate(units.CODES.items()):
        f = repo / "kr" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        law_id = "011357" if name == "민법" else f"9000{i:02d}"
        f.write_text(f"---\n제목: {name}\n법령MST: 1\n법령ID: '{law_id}'\n법령구분: 법률\n---\n\n# {name}\n\n##### 제1조 (목적)\n\n시험용.\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=HERE.parents[2], help="lawlean checkout with scripts/interp_export.py")
    args = ap.parse_args()
    py = sys.executable
    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        runs(tmp_p / "runs", tmp_p / "sym")
        corpus(tmp_p / "corpus", args.src)
        built = tmp_p / "built"
        cmd = [py, str(args.src / "scripts" / "interp_export.py"), "write", str(tmp_p / "runs"), "--sym-run-root", str(tmp_p / "sym"),
               "--corpus-repo", str(tmp_p / "corpus"), "--dest", str(built), "--plain", "--split-bytes", "300"]
        done = subprocess.run(cmd, cwd=args.src, capture_output=True, text=True, encoding="utf-8")
        if done.returncode != 0:
            sys.stderr.write(done.stdout + done.stderr)
            return done.returncode
        if OUT.exists():
            shutil.rmtree(OUT)
        data, lean = OUT / "data" / "interp", OUT / "lean" / "interp"
        shutil.copytree(built, data)
        for p in sorted((data / "blobs").rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(data)
            names_lean = any(
                f["path"].endswith(".lean") and (f["sha256"] == p.name or any(x["sha256"] == p.name for x in f.get("split", {}).get("parts", [])))
                for st in list(data.glob("laws/*/*/stages.json")) + list(data.glob("studies/*/stages.json"))
                for e in json.loads(st.read_text(encoding="utf-8"))["entries"] for f in e["files"])
            if names_lean:
                (lean / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(lean / rel))
        index = json.loads((data / "index.json").read_text(encoding="utf-8"))
        index["lean_split"] = {"blobs": sum(1 for _ in (lean / "blobs").rglob("*") if _.is_file()), "url": "../lean/",
                               "rule": "blobs named by a .lean file path are stored in the Lean tree at the same path"}
        (data / "index.json").write_text(json.dumps(index, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        (data / "provenance.json").write_text(json.dumps({"exporter": {"repo": "lawlean", "note": "interp_export.py write (fixture)"}, "run_ids": {
            "free": [FREE_RUN], "haiku": ["sym_run-haiku_demo"], "studies": [STUDY_RUN]}}, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        (OUT / "data" / "export.json").write_text(json.dumps({"schema": "lawlean.export/v2", "lean": {"url": "../lean/"}}, indent=1) + "\n", encoding="utf-8", newline="\n")
        (OUT / "lean" / "export.json").write_text(json.dumps({"schema": "lawlean.lean/v1"}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
