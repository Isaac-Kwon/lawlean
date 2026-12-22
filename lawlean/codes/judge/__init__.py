# SPDX-License-Identifier: Apache-2.0
"""F6.6 judge harness for the 육법 interpretation records.

Prepares blinded packets and reads verdict files. It never calls a model: the judge is a separate run
(PLAN_F6 section 8). Modules: sample (10% stratified, seeded), packets (judge packets + key), verdicts
(verdict reader and summary), seeded (altered record copies and the found rate).
"""
from .packets import make_packets, write_packets
from .sample import sample_units, unit_stratum
from .seeded import make_mutants, mutant_report
from .verdicts import ERROR_TYPES, ITEMS, read_verdicts, summarize

__all__ = ["ERROR_TYPES", "ITEMS", "make_mutants", "make_packets", "mutant_report", "read_verdicts",
           "sample_units", "summarize", "unit_stratum", "write_packets"]
