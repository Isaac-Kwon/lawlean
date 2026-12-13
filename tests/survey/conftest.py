# SPDX-License-Identifier: Apache-2.0
"""The tiny graph run of tests/reader (three laws laid out like a real run), shared by the survey view tests."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("reader_tiny_conftest", Path(__file__).resolve().parents[1] / "reader" / "conftest.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
tiny = _mod.tiny
