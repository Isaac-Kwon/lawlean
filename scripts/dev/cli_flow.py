# SPDX-License-Identifier: Apache-2.0
"""Print the command-flow data for a CLI schema JSON read from stdin (used by cli_docs.py through LAWLEAN_PYTHON).

    python scripts/dev/cli_flow.py < cli-schema.json > command-flow.json

The logic lives in lawlean/cli/flow.py.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.cli.flow import build_flow  # noqa: E402


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stdout.write(json.dumps(build_flow(json.load(sys.stdin)), ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
