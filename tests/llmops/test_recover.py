"""Batch recovery against a mocked API and a tiny synthetic pipeline output. No network, no key."""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import recover  # noqa: E402

def batch(i, status="ended", archived=None, created="2026-12-10T00:00:00Z"):
    return {"id": f"msgbatch_{i}", "created_at": created, "processing_status": status, "ended_at": None,
            "request_counts": {"succeeded": 2}, "archived_at": archived}


class FakeClient:
    def __init__(self, batches):
        self.messages = self
        self.batches = self
        self._b = batches

    def list(self, limit=20):
        return iter([type("B", (), {"to_dict": lambda s, mode=None, b=b: b})() for b in self._b])


def test_list_since_and_expiry():
    c = FakeClient([batch(1), batch(2, created="2026-11-01T00:00:00Z")])
    rows = recover.list_batches(c, "2026-12-01")
    assert [r["id"] for r in rows] == ["msgbatch_1"]
    assert rows[0]["results_expire_at"].startswith("2027-01-08")
