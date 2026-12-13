# SPDX-License-Identifier: Apache-2.0
"""Device memory sampling with nvidia-smi (all processes of the device, so report it against a baseline)."""
from __future__ import annotations

import subprocess
import tempfile
from contextlib import contextmanager

_QUERY = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "--id=0"]


def used_mib() -> int:
    return int(subprocess.run(_QUERY, capture_output=True, text=True, check=True).stdout.split()[0])


def total_mib() -> int:
    q = ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits", "--id=0"]
    return int(subprocess.run(q, capture_output=True, text=True, check=True).stdout.split()[0])


@contextmanager
def sampler(every_ms: int = 100):
    """with sampler() as mem: ... → mem["baseline_mib"], mem["peak_mib"], mem["delta_mib"] after the block."""
    mem = {"baseline_mib": used_mib()}
    with tempfile.TemporaryFile("w+") as fh:
        p = subprocess.Popen(_QUERY + ["-lms", str(every_ms)], stdout=fh, stderr=subprocess.DEVNULL)
        try:
            yield mem
        finally:
            p.terminate()
            p.wait()
            fh.seek(0)
            values = [int(x) for x in fh.read().split() if x.isdigit()]
            mem["peak_mib"] = max(values, default=mem["baseline_mib"])
            mem["delta_mib"] = mem["peak_mib"] - mem["baseline_mib"]
