# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.llmops.policy import batch_upload_workers, bench_worker_spec, bench_workers  # noqa: E402


def test_anthropic_batch_upload_clamped_with_warning():
    warned = []
    assert batch_upload_workers("anthropic", True, 8, warn=warned.append) == 1
    assert len(warned) == 1
    assert batch_upload_workers("anthropic", True, None, warn=warned.append) == 1
    assert batch_upload_workers("anthropic", True, 1, warn=warned.append) == 1
    assert len(warned) == 1


def test_non_batch_keeps_n():
    assert batch_upload_workers("anthropic", False, 8) == 8
    assert batch_upload_workers("ollama", False, 8) == 8


def test_bench():
    warned = []
    assert bench_workers("anthropic", [1, 2, 4], warn=warned.append) == [1]
    assert len(warned) == 1
    assert bench_workers("openai", [1, 2, 4], warn=warned.append) == [1, 2, 4]


def test_bench_spec_from_client():
    from types import SimpleNamespace as NS
    warned = []
    assert bench_worker_spec(NS(backend="anthropic"), "1,2,4,8", warn=warned.append) == "1"
    pool = NS(backend="pool", eps=[NS(client=NS(backend="ollama")), NS(client=NS(backend="anthropic"))])
    assert bench_worker_spec(pool, "8", warn=warned.append) == "1"
    assert len(warned) == 2
    assert bench_worker_spec(NS(backend="ollama"), "1,8", warn=warned.append) == "1,8"
    assert len(warned) == 2
