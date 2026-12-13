# SPDX-License-Identifier: Apache-2.0
"""Write the viewer's precedent data: the case files plus the Lean text of each case and of the provisions.

    python -m lawlean.precedent.export ../../lawlean-viewer/src/precedents/data.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from lawlean.export.provenance import authored

ROOT = Path(__file__).resolve().parents[2]
CASES = Path(__file__).resolve().parent / "cases"
LEAN = ROOT / "lean" / "Lawlean"


def load_cases() -> list[dict]:
    """Newest first."""
    cases = [json.loads(p.read_text(encoding="utf-8")) for p in CASES.glob("*.json")]
    return sorted(cases, key=lambda c: c["decided"], reverse=True)


def case_lean(case_id: str) -> str:
    text = (LEAN / "Precedent" / "Controller.lean").read_text(encoding="utf-8")
    return re.search(rf"-- BEGIN J{case_id}\n(.*?)-- END J{case_id}\n", text, re.S)[1].rstrip()


def decl(path: Path, name: str) -> str:
    """One top-level declaration with its doc comment, up to the next blank line."""
    lines = path.read_text(encoding="utf-8").split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith(f"def {name} "))
    first = start
    while first and lines[first - 1].startswith("/--"):
        first -= 1
    end = start
    while end < len(lines) and lines[end].strip():
        end += 1
    return "\n".join(lines[first:end])


def statute_lean() -> dict[str, str]:
    """Lean of the modelled provisions the pilot cases turn on."""
    return {
        "L011357.A2.I5": decl(LEAN / "Examples" / "SymPIPA.lean", "«개인정보처리자»"),
        "L011357.A18.P1": decl(LEAN / "Precedent" / "Basic.lean", "A18.P1"),
        "L011357.A19": decl(LEAN / "Precedent" / "Basic.lean", "A19"),
    }


def export() -> dict:
    return {"made": authored(ROOT, "lawlean/precedent/cases"), "statute": statute_lean(), "cases": [{**c, "lean": case_lean(c["id"])} for c in load_cases()]}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(export(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
