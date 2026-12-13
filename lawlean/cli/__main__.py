# SPDX-License-Identifier: Apache-2.0
"""``python -m lawlean.cli`` is the same as ``lawlean-cli``."""
import sys

from lawlean.cli.main import main

sys.exit(main())
