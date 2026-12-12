import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.llmops.policy import batch_upload_workers, bench_workers  # noqa: E402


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
