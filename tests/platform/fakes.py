# SPDX-License-Identifier: Apache-2.0
"""Test entry points for the daemon and its worker: the real code with the corpus pin check stubbed, because a
synthetic test corpus has no git HEAD. Run as `python fakes.py daemon|worker [args]`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.platform import pins  # noqa: E402


def fake_verify(cfg, names):
    return [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)]


pins.verify = fake_verify

if __name__ == "__main__":
    role, args = sys.argv[1], sys.argv[2:]
    if role == "cli":                    # the CLI as a remote host would run it (inline commands of `--remote`)
        from lawlean.cli.main import main as cli_main

        sys.exit(cli_main(args))
    if role == "daemon":
        from lawlean.daemon.main import main

        sys.exit(main(args, worker_argv=[sys.executable, __file__, "worker"]))
    from lawlean.daemon.worker import main

    sys.exit(main(args))
