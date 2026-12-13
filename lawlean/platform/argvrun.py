# SPDX-License-Identifier: Apache-2.0
"""Start a script with its arguments read from a file: ``python -m lawlean.platform.argvrun <args.json>``.

Windows refuses a command line over 32,767 characters (WinError 206), and a stage over thousands of law names
passes that. The executor writes the argument list (everything after the interpreter) to ``args.json`` in the
run directory and starts this module instead; the script runs as ``__main__`` with the same ``sys.argv`` it
would have had, so no script needs to know.
"""
from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

LIMIT = 12_000       # characters of arguments above which they go through a file


def too_long(argv: list[str]) -> bool:
    return sum(len(a) + 1 for a in argv) > LIMIT


def wrap(argv: list[str], directory: Path) -> list[str]:
    """argv = [python, script | -m module, args...] -> the same program started through a file."""
    if not too_long(argv):
        return argv
    directory.mkdir(parents=True, exist_ok=True)
    f = directory / "args.json"
    f.write_text(json.dumps(argv[1:], ensure_ascii=False), encoding="utf-8")
    return [argv[0], "-m", "lawlean.platform.argvrun", str(f)]


def main(argv: list[str] | None = None) -> int:
    args = json.loads(Path((argv if argv is not None else sys.argv[1:])[0]).read_text(encoding="utf-8"))
    if args[0] == "-m":
        sys.argv = [args[1], *args[2:]]
        runpy.run_module(args[1], run_name="__main__", alter_sys=True)
    else:
        script = Path(args[0]).resolve()
        sys.argv = [str(script), *args[1:]]
        sys.path.insert(0, str(script.parent))
        runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
