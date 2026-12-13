#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""`python -m lawlean.llmops.lawgo` as a script, for the stages lawgo_collect, lawgo_build and lawgo_reconcile."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lawlean.llmops.lawgo import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
