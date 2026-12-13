# SPDX-License-Identifier: Apache-2.0
"""Where the optional ``lawlean_ml`` package lives.

lawlean-ml sits in this repository as ``ml/`` (its own package and install step; the core install does not pull its
dependencies) and imports ``lawlean`` directly. Order, first hit wins:

1. ``<repository>/ml``;
2. ``LAWLEAN_ML_PATH``: a directory that holds ``lawlean_ml/``;
3. ``<workspace>/lawlean-ml`` and ``lawlean-ml`` beside this checkout: the former sibling repository, kept as a fallback.
"""
from __future__ import annotations

import os
from pathlib import Path

from lawlean.platform import config


def candidates(workspace: Path | None = None) -> list[Path]:
    root = config.repo_root()
    out: list[Path] = [root / "ml"]
    if os.environ.get("LAWLEAN_ML_PATH"):
        out.append(Path(os.environ["LAWLEAN_ML_PATH"]).expanduser())
    if workspace is not None:
        out.append(workspace / "lawlean-ml")
    out.extend([root.parent / "lawlean-ml", root.parent.parent / "lawlean-ml"])
    return out


def ml_dir(workspace: Path | None = None) -> Path | None:
    """The directory to put on ``sys.path`` / ``PYTHONPATH`` for ``import lawlean_ml``, or ``None`` when absent."""
    for p in candidates(workspace):
        if (p / "lawlean_ml").is_dir():
            return p.resolve()
    return None
