# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "interp"))      # interp_fixtures: the invented graph and cache
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
