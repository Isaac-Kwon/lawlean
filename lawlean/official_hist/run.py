# SPDX-License-Identifier: Apache-2.0
"""The command line of the history scripts: the options of lawlean.official_net.run plus --workers and a per-class --sample."""
from __future__ import annotations

import argparse

from lawlean.official_net import run as _run
from lawlean.platform import parallel

from .common import PER_CLASS


def parser(doc: str, date: bool = False) -> argparse.ArgumentParser:
    ap = _run.parser(doc)
    ap.set_defaults(sample=PER_CLASS)
    for act in ap._actions:
        if act.dest == "sample":
            act.help = f"rows of every class written to sample.jsonl for hand judgement (default {PER_CLASS}; 0 = none)"
    parallel.add_args(ap)
    if date:
        _run.add_date(ap)
    return ap


main = _run.main
