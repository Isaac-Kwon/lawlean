# SPDX-License-Identifier: Apache-2.0
"""Annex (별표) values: interface only, waiting for the annex run.

TODO(annex run): the values of the tables in 별표 are not read yet. When the `files` run exists, `read` returns one
dict per value in the same shape as `distribution.Dist.add` takes (concept, occurrence from `values.occurrences`, force,
uid of the annex unit, law uid, flag) and the stage adds them to the distribution and to the candidate units of a range
(a decree annex often holds the value a statute range delegates). Until then `read` returns nothing and the counts
carry `annex_values: 0` and `annex_status: todo`, so a reader never mistakes the tables for annex-complete.
"""
from __future__ import annotations

from pathlib import Path

STATUS = "todo"


def read(run: Path | None) -> list[dict]:
    """Annex occurrences of an annex run. Not implemented: always empty."""
    return []
