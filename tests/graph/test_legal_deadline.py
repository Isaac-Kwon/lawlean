# SPDX-License-Identifier: Apache-2.0
"""SP6: `lawlean.graph.legal.deadline` agrees with `Lawlean.Foundation.expiry` (Lean) over modes and dates.

Python's `deadline` always moves a last day on a Sunday (and Saturday, with `saturday_off`) or holiday to the next
working day, so it models the modes that roll over (`civil`, `criminalProcedure`; `civil` with a period that starts
at 00:00 counts the first day). The modes that never roll over (`criminalExecution`, `criminalLimitationOrDetention`,
`adminBurden`, `enforcementDate`) are compared on cases whose last day is a working day, where rolling changes
nothing. The Lean side is evaluated by `lake env lean` on one generated file; the test skips without `lake`.
"""
from __future__ import annotations

import datetime as dt
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lawlean.graph.legal import deadline  # noqa: E402

# mode -> (Lean mode, startsAtMidnight, Python count_first_day, rolls)
MODES = {
    "civil": ("civil", False, False, True),
    "civilMidnight": ("civil", True, True, True),
    "criminalProcedure": ("criminalProcedure", False, False, True),
    "criminalExecution": ("criminalExecution", False, True, False),
    "criminalLimitationOrDetention": ("criminalLimitationOrDetention", False, True, False),
    "adminBurden": ("adminBurden", False, True, False),
    "enforcementDate": ("enforcementDate", False, False, False),
}
HOLIDAYS = {dt.date(2026, 1, 1), dt.date(2026, 2, 16), dt.date(2026, 2, 17), dt.date(2026, 2, 18), dt.date(2026, 3, 2),
            dt.date(2026, 5, 5), dt.date(2026, 12, 25), dt.date(2027, 1, 1)}


def is_off(d: dt.date) -> bool:
    return d.weekday() >= 5 or d in HOLIDAYS


def cases() -> list[tuple[str, dt.date, str, int]]:
    rng = random.Random(20261213)
    out = []
    starts = [dt.date(2026, 2, 13) + dt.timedelta(days=i) for i in range(0, 20)]      # around a long holiday
    starts += [dt.date(2026, 12, 20) + dt.timedelta(days=i) for i in range(0, 14)]    # year end
    starts += [dt.date(2026, 1, 1) + dt.timedelta(days=rng.randrange(0, 360)) for _ in range(10)]
    for mode in MODES:
        for s in starts:
            for unit, n in [("day", 1), ("day", 5), ("day", 7), ("day", 10), ("day", 30), ("week", 1), ("week", 2),
                            ("day", rng.randrange(1, 90)), ("week", rng.randrange(1, 12))]:
                out.append((mode, s, unit, n))
    return out


def python_result(mode: str, s: dt.date, unit: str, n: int) -> dt.date | None:
    _, _, count_first, rolls = MODES[mode]
    if rolls:
        return deadline(s, n, unit, count_first_day=count_first, holidays=HOLIDAYS, saturday_off=True)
    end = deadline(s, n, unit, count_first_day=count_first, holidays=frozenset(), saturday_off=False)
    # Python always skips Sundays; with no roll in Lean the comparison is meaningful only when the day is a working day
    return end if not is_off(deadline_raw(s, n, unit, count_first)) else None


def deadline_raw(s: dt.date, n: int, unit: str, count_first: bool) -> dt.date:
    """The last day before any holiday rule (Lean `lastDay`)."""
    first = s if count_first else s + dt.timedelta(days=1)
    return first + dt.timedelta(days=(7 * n if unit == "week" else n) - 1)


def lean_source(cs: list) -> str:
    lines = ["import Lawlean.Foundation.Period", "open Lawlean.Foundation", ""]
    for i, (mode, s, unit, n) in enumerate(cs):
        lean_mode, midnight, _, _ = MODES[mode]
        lo = s.toordinal()
        offs = [d for d in range(lo, lo + 7 * n + 40) if is_off(dt.date.fromordinal(d))]
        length = f".weeks {n}" if unit == "week" else f".days {n}"
        lines.append(f"#eval ({i}, expiry (PeriodMode.{lean_mode}.rule {str(midnight).lower()}) "
                     f"(fun d => [{', '.join(map(str, offs))}].contains d) {lo} ({length}))")
    return "\n".join(lines) + "\n"


BUILT = ROOT / "lean" / ".lake" / "build" / "lib" / "lean" / "Lawlean" / "Foundation" / "Period.olean"


@pytest.mark.skipif(not shutil.which("lake"), reason="lake not on PATH")
@pytest.mark.skipif(not BUILT.is_file(), reason="the Lean library is not built here (run `lake build` in lean/ first)")
def test_deadline_matches_foundation_expiry(tmp_path):
    cs = cases()
    f = tmp_path / "Differential.lean"
    f.write_text(lean_source(cs), encoding="utf-8")
    r = subprocess.run(["lake", "env", "lean", str(f)], cwd=ROOT / "lean", capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
    got = {int(m.group(1)): int(m.group(2)) for m in re.finditer(r"\((\d+), some (\d+)\)", r.stdout)}
    assert len(got) == len(cs), f"Lean answered {len(got)} of {len(cs)} cases"
    compared = 0
    for i, (mode, s, unit, n) in enumerate(cs):
        want = python_result(mode, s, unit, n)
        if want is None:
            continue
        compared += 1
        assert dt.date.fromordinal(got[i]) == want, (mode, s.isoformat(), unit, n, dt.date.fromordinal(got[i]), want)
    assert compared > len(cs) * 0.8


def test_deadline_civil_examples():
    """Fixed examples: a last day on a holiday rolls on; no holidays, a Monday start, 7 days."""
    s = dt.date(2026, 3, 2)      # a holiday itself; the period starts on it
    assert deadline(dt.date(2026, 2, 13), 5, "day", holidays=HOLIDAYS) == dt.date(2026, 2, 19)
    assert deadline(s, 7, "day", holidays=frozenset()) == dt.date(2026, 3, 9)
