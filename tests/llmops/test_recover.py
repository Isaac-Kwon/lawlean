"""Batch recovery against a mocked API and a tiny synthetic pipeline output. No network, no key."""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import recover, runs  # noqa: E402

spec = importlib.util.spec_from_file_location("batch_recover", ROOT / "scripts" / "batch_recover.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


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


def test_fetch_all_second_run_downloads_nothing(tmp_path, monkeypatch):
    fake = FakeClient([batch(1), batch(2), batch(3, "in_progress"), batch(4, archived="2026-12-11T00:00:00Z")])
    got = []

    def download(bid, path):
        got.append(bid)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n", encoding="utf-8")

    monkeypatch.setattr(cli, "api", lambda: type("C", (), {"client": fake, "download": staticmethod(download)})())
    cli.main(["fetch-all", "--runs", str(tmp_path)])
    assert got == ["msgbatch_1", "msgbatch_2"]
    cli.main(["fetch-all", "--runs", str(tmp_path)])
    assert len(got) == 2
    (rd,) = tmp_path.iterdir()
    assert "-batch-recover-" in rd.name
    m = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    assert m["stage"] == "batch-recover" and len(m["outputs"]) == 3
    assert m["params"]["stats"]["downloaded"] == 0 and len(m["history"]) == 1


def test_run_dirs(tmp_path):
    a = runs.new_run_dir(tmp_path, "batch-recover")
    assert runs.latest_run_dir(tmp_path, "batch-recover") == a
    assert runs.latest_run_dir(tmp_path, "other") is None
