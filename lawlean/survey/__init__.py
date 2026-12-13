# SPDX-License-Identifier: Apache-2.0
"""Parsing-only analyses (wave 11): rules over the parsed corpus and the reference graph. No model, no Lean.

Every analysis is a function that reads the adopted runs, returns its tables, and is run through ``scripts/survey.py``.
Results are review candidates, not errors. See ``common`` for the shared plumbing.
"""
