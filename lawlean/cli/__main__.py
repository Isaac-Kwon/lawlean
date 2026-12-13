"""``python -m lawlean.cli`` is the same as ``lawlean-cli``."""
import sys

from lawlean.cli.main import main

sys.exit(main())
