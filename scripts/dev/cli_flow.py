# SPDX-License-Identifier: Apache-2.0
"""Print the command-flow data and the expected plans for a CLI schema JSON read from stdin (used by cli_docs.py through LAWLEAN_PYTHON).

    python scripts/dev/cli_flow.py < cli-schema.json > command-flow.json

The logic lives in lawlean/cli/flow.py.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.cli.flow import build_flow, expected_plans  # noqa: E402
from lawlean.cli.flowplan import expected_scripts  # noqa: E402


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    flow = build_flow(json.load(sys.stdin))
    sys.stdout.write(json.dumps({"flow": flow, "plans": expected_plans(flow), "scripts": expected_scripts(flow)}, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
