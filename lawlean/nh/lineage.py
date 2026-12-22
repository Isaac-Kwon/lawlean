# SPDX-License-Identifier: Apache-2.0
"""FN4: lineage block of a no-harness run manifest.

`lineage_block(run_dir, manifest)` collects, for a run directory written by an agent without the harness:
the model, the prompt file and its sha256, the input files and their sha256 (recomputed and compared with the
manifest), the output files and their sha256, the Lean toolchain, the compile result, `#print axioms` per
theorem, counts (theorems, defs, structures, sorry, axiom) and whether a `satisfiable`-like theorem exists.
Nothing is written to the run directory; callers decide where the updated manifest goes.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from lawlean.nh import check, leanrun, leanscan
from lawlean.quality import runio

SCHEMA = "lawlean.nh_lineage/v1"
_AX = re.compile(r"'([^']+)' depends on axioms: \[(.*?)\]", re.S)
_NOAX = re.compile(r"'([^']+)' does not depend on any axioms")


def parse_axioms(output: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for m in _AX.finditer(output):
        out[m.group(1)] = [a.strip() for a in m.group(2).replace("\n", " ").split(",") if a.strip()]
    for m in _NOAX.finditer(output):
        out[m.group(1)] = []
    return out


def axiom_command(names: list[str]) -> str:
    return "\n" + "\n".join(f"#print axioms {n}" for n in names) + "\n"


def axioms_summary(per: dict[str, list[str]]) -> dict:
    tally: dict[str, int] = {}
    for ax in per.values():
        for a in ax:
            tally[a] = tally.get(a, 0) + 1
    return {"theorems": len(per), "without_axioms": sum(1 for v in per.values() if not v),
            "axiom_use": dict(sorted(tally.items())),
            "union": sorted(tally), "uses_sorryAx": "sorryAx" in tally}


def output_files(run: Path, manifest: dict) -> list[Path]:
    """Outputs named by the manifest plus every .lean file of the run (a Lake project's .lake is skipped)."""
    found: dict[str, Path] = {}
    for o in manifest.get("outputs", []) or []:
        p = run / (o["file"] if isinstance(o, dict) else o)
        if p.is_file():
            found[str(p)] = p
        elif p.is_dir():
            for q in sorted(p.rglob("*")):
                if q.is_file() and ".lake" not in q.parts:
                    found[str(q)] = q
    for q in sorted(run.rglob("*.lean")):
        if ".lake" not in q.relative_to(run).parts:
            found[str(q)] = q
    for n in ("NOTES.md", "lakefile.toml", "lean-toolchain"):
        if (run / n).is_file():
            found.setdefault(str(run / n), run / n)
    return sorted(found.values())


def _sha_entry(p: Path, base: Path) -> dict:
    return {"file": p.relative_to(base).as_posix(), "sha256": runio.sha256(p), "bytes": p.stat().st_size}


def inputs_block(manifest: dict, ws: Path) -> list[dict]:
    out = []
    for i in manifest.get("inputs", []) or []:
        rel = i.get("path") or i.get("file") or ""
        p = ws / rel
        e = {"path": rel, **{k: v for k, v in i.items() if k not in ("path", "file", "sha256")},
             "sha256_manifest": i.get("sha256")}
        if p.is_file():
            e["sha256_actual"] = runio.sha256(p)
            e["verified"] = e["sha256_actual"] == i.get("sha256")
        else:
            e["verified"] = None
            e["note"] = "file not found"
        out.append(e)
    return out


def collect_axioms(run: Path, files: list[Path], lake_dir: Path, log=lambda s: None) -> dict:
    """Run Lean with `#print axioms` appended for every theorem. Single files compile from `lake_dir`; the
    modules of a Lake project compile in import order in a work copy (never in the run directory)."""
    leans = [f for f in files if f.suffix == ".lean"]
    per: dict[str, list[str]] = {}
    unresolved: list[str] = []
    errors: list[str] = []
    if leanrun.is_project(run):
        with leanrun.ProjectWork(run) as w:
            for mod in leanrun.module_order(w.modules):
                f = w.modules[mod]
                names = [d.full for d in leanscan.scan(f.read_text(encoding="utf-8")).decls if d.kind in ("theorem", "lemma")]
                log(f"axioms {mod}: {len(names)} theorems")
                built = w.compile(mod)               # leaves the olean for the modules that import it
                r = w.compile(mod, axiom_command(names)) if names else built
                got = parse_axioms(r["stdout"] + r["stderr"])
                per.update({f"{mod}:{k}": v for k, v in got.items()})
                unresolved += [f"{mod}:{n}" for n in names if n not in got]
                if r["exit"] != 0:
                    errors.append(f"{mod}: exit {r['exit']}")
    else:
        import tempfile
        for f in leans:
            names = [d.full for d in leanscan.scan(f.read_text(encoding="utf-8")).decls if d.kind in ("theorem", "lemma")]
            log(f"axioms {f.name}: {len(names)} theorems")
            with tempfile.TemporaryDirectory(prefix="nh_ax_") as td:
                tmp = Path(td) / f.name
                tmp.write_text(f.read_text(encoding="utf-8") + axiom_command(names), encoding="utf-8")
                r = leanrun.run_lean(tmp, lake_dir)
            got = parse_axioms(r["stdout"] + r["stderr"])
            per.update({f"{f.name}:{k}" if len(leans) > 1 else k: v for k, v in got.items()})
            unresolved += [n for n in names if n not in got]
            if r["exit"] != 0:
                errors.append(f"{f.name}: exit {r['exit']}")
    return {"per_theorem": per, "summary": axioms_summary(per), "unresolved": unresolved, "run_errors": errors}


def lineage_block(run: Path, manifest: dict, lake_dir: Path, compile_result: dict | None = None,
                  with_axioms: bool = True, log=lambda s: None) -> dict:
    ws = runio.workspace()
    files = output_files(run, manifest)
    leans = [f for f in files if f.suffix == ".lean"]
    prompt_rel = manifest.get("prompt") or ("prompt.md" if (run / "prompt.md").is_file() else None)
    prompt = None
    if prompt_rel and (run / prompt_rel).is_file():
        prompt = _sha_entry(run / prompt_rel, run)
    cnt = {"theorems": 0, "defs": 0, "structures": 0, "inductives": 0, "opaque": 0, "axioms": 0, "sorry": 0,
           "lines": 0, "files": len(leans)}
    sat = []
    for f in leans:
        sc = leanscan.scan(f.read_text(encoding="utf-8"), f.relative_to(run).as_posix())
        c = check.counts(sc)
        for k in cnt:
            if k in c:
                cnt[k] += c[k]
        sat += [f"{sc.path}:{n}" for n in c["satisfiable_theorems"]]
    cnt["satisfiable_theorem"] = bool(sat)
    block = {
        "schema": SCHEMA,
        "recorded_at": dt.datetime.now().isoformat(timespec="seconds"),
        "recorded_by": {"tool": "scripts/codes_free.py record", "code_commit": _commit()},
        "model": manifest.get("model"),
        "prompt": prompt,
        "inputs": inputs_block(manifest, ws),
        "outputs": [_sha_entry(f, run) for f in files],
        "lean_toolchain": {"declared": manifest.get("lean_toolchain"), "lake_project": leanrun.toolchain_declared(lake_dir),
                           "lean_version": leanrun.lean_version(lake_dir)},
        "compile": compile_result,
        "counts": cnt,
        "satisfiable": {"present": bool(sat), "theorems": sat,
                        "consistency": "checked" if sat else "absent"},
    }
    if with_axioms:
        block["axioms"] = collect_axioms(run, files, lake_dir, log)
    return block


def _commit() -> str:
    try:
        return runio.git(runio.ROOT, "rev-parse", "HEAD")
    except (RuntimeError, OSError):
        return ""


def merged_manifest(manifest: dict, block: dict) -> dict:
    out = dict(manifest)
    out["lineage"] = block
    return out
