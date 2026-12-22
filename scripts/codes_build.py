# SPDX-License-Identifier: Apache-2.0
"""Multi-code build of the interpretations of the six basic codes (F6.3, F6.4).

  brief     make the run directory of one chunk and write the brief (system.md, task.md, lineage.json with the prompt hash)
  check     validate one IR file against the unit listing (coverage, xref targets, names, vocabulary); writes nothing
  build     check, then emit Lean (lean/Lawlean/Codes/<Code>/), REVIEW.md, vocab.json and the unit records of the run
  coverage  code-level coverage of the accepted IR; writes nothing

The tool never calls a model. Format of the IR: docs/method/codes-ir.md. The screen is the summary it prints (no live view
is needed for a run of seconds); `--no-tui` is accepted for the daemon.
[한국어] 해석 IR 을 검증하고 Lean 과 검토표, 단위 기록으로 내보낸다. 모델은 호출하지 않는다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.codes.build import build as bld  # noqa: E402
from lawlean.codes.build import emit, model, unitlist, vocab  # noqa: E402
from lawlean.platform import runs  # noqa: E402

STAGE = "codes-build"
BRIEF_STAGE = "f6-interpret"


def workspace() -> Path:
    for p in [ROOT, *ROOT.parents]:
        if (p / "data" / "legalize-kr").exists():
            return p
    return ROOT.parent


def pin() -> str:
    lock = json.loads((ROOT / "corpus.lock.json").read_text(encoding="utf-8"))
    return next(c["commit"] for c in lock["corpora"] if c["name"] == "legalize-kr")


def base_fields() -> dict:
    return {"code": runs.code_info(), "corpus": {"lock_sha256": runs.sha256_file(ROOT / "corpus.lock.json"),
                                                   "pins": [{"name": "legalize-kr", "commit": pin()}]}}


def listing(ws: Path, units_dir: str | None) -> Path:
    if units_dir:
        return Path(units_dir)
    p = unitlist.find_latest_listing(ws / "out" / "runs")
    if not p:
        raise SystemExit("no unit listing: run scripts/codes_units.py (F6.1) or pass --units-dir")
    return p


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--code", required=True, choices=list(unitlist.CODES), help="which of the six basic codes (one of the choices)")
        p.add_argument("--units-dir", help="directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run")
        p.add_argument("--no-tui", action="store_true", help="accepted for the daemon; there is no live screen")
        p.add_argument("--codes-root", help="default lean/Lawlean/Codes of this checkout")
        p.add_argument("--no-corpus", action="store_true", help="skip the corpus pin and file-hash check (fixtures only)")

    b = sub.add_parser("brief", help="run directory + brief of one chunk")
    common(b)
    b.add_argument("--chunk", required=True, help="chunk id, CODE-NNN (e.g. constitution-001)")
    b.add_argument("--articles", required=True, help="e.g. A1..A9 or A1,A3 (the chunk, from state.json of F6.5)")
    b.add_argument("--out", help="run directory to use (default: a new run under out/runs)")
    b.add_argument("--prompts", help="directory with system.md and task.md (default prompts/f6)")

    for name in ("check", "build"):
        c = sub.add_parser(name, help=f"{name} one IR file")
        common(c)
        c.add_argument("--ir-file", required=True, help="the IR file the model wrote")
        c.add_argument("--chunk", help="chunk id (default: the IR's `chunk` header or its file name)")
        c.add_argument("--articles", help="the chunk's articles; every one must be in the IR and nothing else")
        c.add_argument("--lineage", help="lineage.json of the brief (prompt hash, run id, model)")
        c.add_argument("--model-version", help="version string the run reported (default: not recorded)")
        if name == "build":
            c.add_argument("--accept", action="store_true", help="copy the IR to lean/Lawlean/Codes/<Code>/ir/ when it is clean")
            c.add_argument("--lake", action="store_true", help="run `lake build Lawlean.Codes.<Code>` and record it (use run_in_background)")
            c.add_argument("--run-dir", help="run directory of the brief (default: a new run)")
    ini = sub.add_parser("init", help="write the empty module of a code (registry, review sheet) from the accepted IR")
    common(ini)
    cv = sub.add_parser("coverage", help="code-level coverage of the accepted IR")
    common(cv)
    return ap


def show(res: bld.Result, verbose: bool = True) -> None:
    for i in res.issues:
        if verbose or i.severity == "error":
            print(i.line())
    c = res.coverage
    print(f"coverage {res.code}: articles {c['articles_done']}/{c['articles_live']} interpreted "
          f"({c['articles_deleted']} deleted listed), units with text {c['units_covered']}/{c['units_with_text']}, "
          f"missing {c['articles_missing']}" + (f" ({', '.join(c['missing_ranges'][:6])}{' ...' if len(c['missing_ranges']) > 6 else ''})" if c["missing_ranges"] else ""))
    if "chunk_expected" in c:
        print(f"chunk: {c['chunk_expected']} articles expected, missing {c['chunk_missing'] or 'none'}")
    print(f"result: {len(res.errors)} errors, {sum(1 for i in res.issues if i.severity == 'warn')} warnings")


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    a = parser().parse_args(argv)
    ws = workspace()
    ldir = listing(ws, a.units_dir)
    units = unitlist.load_dir(ldir)
    if a.code not in units:
        raise SystemExit(f"{ldir} has no listing for {a.code}")
    lean_dir = ROOT / "lean"
    lean_root = lean_dir / "Lawlean"
    codes_root = Path(a.codes_root) if a.codes_root else lean_root / "Codes"
    cu = units[a.code]
    P = pin()

    if a.cmd == "brief" or getattr(a, "articles", None):
        from lawlean.codes.build import brief as briefmod
    if a.cmd == "brief":
        arts = briefmod.expand_range(cu, a.articles)
        prompts = Path(a.prompts) if a.prompts else ROOT / "prompts" / "f6"
        run = runs.read(Path(a.out) / "manifest.json", ws) if a.out and (Path(a.out) / "manifest.json").exists() else None
        run = run or runs.create(ws / "out", BRIEF_STAGE, **base_fields(), params={"code": a.code, "chunk": a.chunk, "articles": a.articles,
                                                                  "command": "codes_build.py brief"})
        d = run.dir
        (d / "ir").mkdir(exist_ok=True)
        (d / "brief").mkdir(exist_ok=True)
        ir_path = (d / "ir" / f"{a.chunk}.codes")
        out = briefmod.compose(prompts, cu, a.code, a.chunk, arts, str(ir_path), codes_root, model.subject_classes(lean_root),
                               model.FORMS, emit.existing_sources(lean_root),
                               f"py scripts/codes_build.py check --code {a.code} --ir-file {ir_path} --chunk {a.chunk} "
                               f"--articles {a.articles} --units-dir {ldir} --no-tui")
        (d / "brief" / "system.md").write_text(out["system"], encoding="utf-8", newline="\n")
        (d / "brief" / "task.md").write_text(out["task"], encoding="utf-8", newline="\n")
        lin = {"schema": "lawlean.codes-lineage/v1", "run_id": run.id, "chunk_id": a.chunk, "code": a.code, "articles": a.articles,
               "prompt_hash": out["prompt_hash"], "prompt_files": out["prompt_files"],
               "model": {"name": "fable", "version": "not recorded"}, "units_listing": str(ldir.name)}
        (d / "lineage.json").write_text(json.dumps(lin, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(d)
        print(f"prompt_hash {out['prompt_hash']}")
        print(f"system {d / 'brief' / 'system.md'}\ntask   {d / 'brief' / 'task.md'}\nIR to write: {ir_path}")
        return 0

    if a.cmd == "init":
        res = bld.build_code(a.code, units, codes_root, lean_root, [], pin=P, write=True, check_corpus=False)
        show(res, verbose=False)
        print("\n".join(str(f) for f in res.files))
        return 0 if not res.errors else 1

    if a.cmd == "coverage":
        res = bld.build_code(a.code, units, codes_root, lean_root, [], pin=P, write=False, check_corpus=False)
        show(res, verbose=False)
        return 0 if not res.errors else 1

    ir_file = Path(a.ir_file)
    lin = json.loads(Path(a.lineage).read_text(encoding="utf-8")) if a.lineage else {}
    if a.model_version:
        lin.setdefault("model", {"name": "fable"})["version"] = a.model_version
    expected = briefmod.expand_range(cu, a.articles) if a.articles else None
    if expected is not None:
        expected = [e for e in expected]
    write = a.cmd == "build"
    res = bld.build_code(a.code, units, codes_root, lean_root, [ir_file], expected=expected, lineage=lin, pin=P, write=write,
                         accept=getattr(a, "accept", False), listing_dir=ldir, workspace=ws, check_corpus=not a.no_corpus,
                         lake=getattr(a, "lake", False), lean_dir=lean_dir)
    show(res)
    if a.cmd == "check":
        return 1 if res.errors else 0
    # ---- run directory: units.jsonl, coverage.json, issues.json, manifest
    run = runs.read(Path(a.run_dir) / "manifest.json", ws) if a.run_dir and (Path(a.run_dir) / "manifest.json").exists() else None
    run = run or runs.create(ws / "out", STAGE, **base_fields(), params={"code": a.code, "command": "codes_build.py build"})
    d = run.dir
    if run.m["status"] == "queued":
        run.set_status("running")
    (d / "units.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in res.records), encoding="utf-8", newline="\n")
    (d / "coverage.json").write_text(json.dumps(res.coverage, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (d / "issues.json").write_text(json.dumps([vars(i) for i in res.issues], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    keep = [("units.jsonl", "codes_records"), ("coverage.json", "codes_coverage"), ("issues.json", "codes_issues")]
    if res.lake:
        (d / "lake.log").write_text(res.lake["output"], encoding="utf-8")
        keep.append(("lake.log", "log"))
    ir_copy = d / "ir" / ir_file.name
    if ir_file.resolve() != ir_copy.resolve():
        ir_copy.parent.mkdir(exist_ok=True)
        ir_copy.write_bytes(ir_file.read_bytes())
    outs = [runs.describe(d / n, n, art) for n, art in keep] + [runs.describe(ir_copy, f"ir/{ir_file.name}", "codes_ir")]
    run.m["outputs"] = outs
    def rel(p: Path) -> str:
        p = p.resolve()
        try:
            return p.relative_to(ws.resolve()).as_posix()
        except ValueError:
            return p.name

    lst = ldir / f"units_{unitlist.CODES[a.code][0]}.jsonl"
    run.m["inputs"] = [{"type": "file", "file": rel(lst), "sha256": runs.sha256_file(lst)},
                       {"type": "file", "file": rel(ir_file), "sha256": runs.sha256_file(ir_file)}]
    run.m["corpus"] = {"lock_sha256": runs.sha256_file(ROOT / "corpus.lock.json"), "pins": [{"name": "legalize-kr", "commit": P}]}
    run.m["code"] = runs.code_info()
    run.m["params"].update({"code": a.code, "ir_file": ir_file.name, "accept": bool(getattr(a, "accept", False))})
    if lin.get("prompt_files"):
        run.m["model"] = {"backend": "claude-code-subagent", "name": lin.get("model", {}).get("name", "fable"), "prompt_files": lin["prompt_files"],
                          "settings": {"version": lin.get("model", {}).get("version", "not recorded"), "prompt_hash": lin.get("prompt_hash")}}
    run.m["counts"] = {"unit": "article", "total": len(res.articles), "ok": 0 if res.errors else len(res.articles), "failed": len(res.errors)}
    run.set_status("failed" if res.errors else "succeeded", {"message": f"{len(res.errors)} errors, see issues.json", "log": "issues.json"} if res.errors else None)
    print(d)
    return 1 if res.errors else 0


if __name__ == "__main__":
    sys.exit(main())
