# SPDX-License-Identifier: Apache-2.0
"""One job: execute a prepared run. Started by the daemon as ``python -m lawlean.daemon.worker <run_id>``."""
from __future__ import annotations

import os
import signal
import sys
import threading

from lawlean.platform import config, executor, runs


def _die_with_parent() -> None:
    sys.stdin.buffer.read()
    os.killpg(0, signal.SIGKILL)


def main(argv: list[str] | None = None) -> int:
    run_id = (argv if argv is not None else sys.argv[1:])[0]
    if sys.stdin.buffer.readline().strip() != b"go":
        return 2
    if sys.platform != "win32":
        threading.Thread(target=_die_with_parent, daemon=True).start()
    cfg = config.load()
    run = runs.Store(cfg.out, cfg.workspace).get(run_id)
    run = executor.run_prepared(cfg, run)
    return 0 if run.status == "succeeded" else 1


if __name__ == "__main__":
    sys.exit(main())
