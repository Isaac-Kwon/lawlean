# SPDX-License-Identifier: Apache-2.0
"""Run `lake env lean` on no-harness outputs: a single file, or the modules of a Lake project in import order.

A single file runs from the Lake project of this repository (`lean/`, Lean core is enough for no-harness
files). A Lake project is never built in place: its sources are copied to a work directory, compiled module
by module with `lake env lean -o`, and the work directory is removed afterwards. `lake build` is not used.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from lawlean.nh import leanscan
from lawlean.quality import runio

TIMEOUT = 3600
_MSG = re.compile(r"^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+): (?P<sev>error|warning|info)\b[: ]*(?P<msg>.*)$", re.M)


def default_lake_dir() -> Path:
    ws = runio.workspace()
    for p in (ws / "lawlean" / "lean", runio.ROOT / "lean"):
        if (p / "lakefile.toml").is_file():
            return p
    raise FileNotFoundError("no Lake project with lakefile.toml found (use --lake-dir)")


def run_lean(file: Path, cwd: Path, args: tuple[str, ...] = (), timeout: int = TIMEOUT) -> dict:
    t0 = time.monotonic()
    try:
        r = subprocess.run(["lake", "env", "lean", *args, str(file)], cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        code, out, err = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        code, out, err = -1, "", "timeout"
    return {"exit": code, "stdout": out, "stderr": err, "seconds": round(time.monotonic() - t0, 1)}


def summarise_output(res: dict) -> dict:
    text = res["stdout"] + "\n" + res["stderr"]
    errors = [m for m in _MSG.finditer(text) if m["sev"] == "error"]
    warnings = [m for m in _MSG.finditer(text) if m["sev"] == "warning"]
    sorry = [m for m in warnings if "sorry" in m["msg"]]
    return {"ok": res["exit"] == 0 and not errors, "exit": res["exit"], "seconds": res["seconds"],
            "errors": len(errors), "warnings": len(warnings), "sorry_warnings": len(sorry),
            "first_errors": [f"{m['file']}:{m['line']}:{m['col']}: {m['msg']}"[:300] for m in errors[:5]]}


def lean_version(lake_dir: Path) -> str:
    r = subprocess.run(["lake", "env", "lean", "--version"], cwd=lake_dir, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return r.stdout.strip()


def toolchain_declared(lake_dir: Path) -> str:
    p = lake_dir / "lean-toolchain"
    return p.read_text(encoding="utf-8").strip() if p.is_file() else ""


def is_project(d: Path) -> bool:
    return (d / "lakefile.toml").is_file() or (d / "lakefile.lean").is_file()


def project_modules(proj: Path) -> dict[str, Path]:
    """module name -> source file, for every .lean under the project except lakefile.lean and .lake."""
    out = {}
    for f in sorted(proj.rglob("*.lean")):
        rel = f.relative_to(proj)
        if ".lake" in rel.parts or f.name == "lakefile.lean":
            continue
        out[".".join(rel.with_suffix("").parts)] = f
    return out


def module_order(mods: dict[str, Path]) -> list[str]:
    deps = {m: [i for i in leanscan.scan(f.read_text(encoding="utf-8")).imports if i in mods] for m, f in mods.items()}
    order, seen = [], set()

    def visit(m: str, stack: tuple = ()) -> None:
        if m in seen or m in stack:
            return
        for d in deps[m]:
            visit(d, stack + (m,))
        seen.add(m)
        order.append(m)

    for m in mods:
        visit(m)
    return order


class ProjectWork:
    """Work copy of a Lake project in which modules can be compiled (with their oleans) one by one."""

    def __init__(self, proj: Path) -> None:
        self.src = proj
        self.dir = Path(tempfile.mkdtemp(prefix="nh_proj_"))
        for f in proj.rglob("*"):
            rel = f.relative_to(proj)
            if f.is_file() and ".lake" not in rel.parts:
                (self.dir / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, self.dir / rel)
        self.modules = project_modules(self.dir)
        self.failed: set[str] = set()

    def compile(self, mod: str, extra_text: str = "", timeout: int = TIMEOUT) -> dict:
        """Compile one module, writing its .olean so that later modules can import it. With extra_text the
        module source is compiled from a copy with the text appended (no olean written)."""
        f = self.modules[mod]
        rel = f.relative_to(self.dir)
        lib = self.dir / ".lake" / "build" / "lib" / "lean"
        if extra_text:
            tmp = f.with_name(f.stem + "__nh_extra.lean")
            tmp.write_text(f.read_text(encoding="utf-8") + extra_text, encoding="utf-8")
            try:
                return run_lean(tmp.relative_to(self.dir), self.dir, (), timeout)
            finally:
                tmp.unlink(missing_ok=True)
        o = lib / rel.with_suffix(".olean")
        o.parent.mkdir(parents=True, exist_ok=True)
        return run_lean(rel, self.dir, ("-o", str(o), "-i", str(o.with_suffix(".ilean"))), timeout)

    def close(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)

    def __enter__(self) -> "ProjectWork":
        return self

    def __exit__(self, *a) -> None:
        self.close()
