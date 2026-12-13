# SPDX-License-Identifier: Apache-2.0
"""Parsing and planning only; no model, binary or GPU."""
from __future__ import annotations

from pathlib import Path

from lawlean_ml.measure import bench, encoder

TABLE = """
|    PP |     TG |    B |   N_KV |   T_PP s | S_PP t/s |   T_TG s | S_TG t/s |      T s |    S t/s |
|-------|--------|------|--------|----------|----------|----------|----------|----------|----------|
|  1024 |    256 |    8 |  10240 |    1.000 |  8192.00 |    4.000 |   512.00 |    5.000 |  2048.00 |
"""


def test_parse_table():
    rows = bench.parse_table(TABLE)
    assert len(rows) == 1 and rows[0]["batch"] == 8 and rows[0]["tg_tps"] == 512.0


def test_command_context_and_device():
    gpu = bench.command(Path("l"), Path("m.gguf"), 8, 1024, 256, "f16", True, False)
    assert gpu[gpu.index("-c") + 1] == "10240" and "-pps" in gpu and gpu[gpu.index("-ngl") + 1] == "99"
    cpu = bench.command(Path("l"), Path("m.gguf"), 1, 8, 8, "f16", False, True)
    assert cpu[cpu.index("--device") + 1] == "none"


def test_sorted_batches_pad_less():
    lengths = [10, 500, 12, 480]
    random_order = encoder.plan_batches(lengths, 2, "random")
    by_length = encoder.plan_batches(lengths, 2, "sorted")
    assert encoder.padding_share(lengths, by_length) < encoder.padding_share(lengths, random_order)
