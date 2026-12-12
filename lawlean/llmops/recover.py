"""Recover Anthropic Message Batches that 13_sym_run submitted, without their batch_state.json.

  list_batches / fetch_all   what the API still holds → raw result files (one per batch)
  recover                    custom_id "r<round>_<i>" → article, rebuilt answers.jsonl + batch_state.json

custom_id i is the position in the list that round submitted: the plan (round 0) or the articles that failed the
round before, in plan order (later rounds). The plan is rebuilt with 13_sym_run.make_plan; every mapping is
cross-checked with the article ids inside the answer (vocab/sanctions/deemings "src" and "id").
"""
from __future__ import annotations

import copy
import csv
import datetime as dt
import importlib.util
import json
import re
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.claude import results_from_file
from lawlean.llmops.runs import ROOT

RESULT_DAYS = 29        # results stay downloadable this long after a batch was created
CID = re.compile(r"^r(\d+)_(\d+)$")
UID = re.compile(r"\b([A-Z]\d+)\.(A\d+(?:_\d+)?)")
SHORT = re.compile(r"^(A\d+(?:_\d+)?)")
TRUST = 0.9             # index-only mappings are used when this share of the checkable ones agrees
RETRIES = 2             # 13_sym_run --retries default
REQUEST_ERRORS = ("errored", "expired", "canceled")


# ---------------------------------------------------------------- list / fetch
def _time(s) -> dt.datetime | None:
    if not s:
        return None
    t = s if isinstance(s, dt.datetime) else dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def describe(batch: dict) -> dict:
    """API batch object (dict) → the fields we report."""
    created = _time(batch.get("created_at"))
    ended = _time(batch.get("ended_at"))
    exp = created + dt.timedelta(days=RESULT_DAYS) if created else None
    return {"id": batch["id"], "created_at": created.isoformat() if created else "",
            "status": batch.get("processing_status", ""), "request_counts": batch.get("request_counts") or {},
            "ended_at": ended.isoformat() if ended else "",
            "results_expire_at": exp.isoformat() if exp else "",
            "archived": bool(batch.get("archived_at"))}


def list_batches(client, since: str = "") -> list[dict]:
    """client: an anthropic.Anthropic (iterating the page object follows all pages). since: ISO date/time."""
    lo = _time(since) if since else None
    out = []
    for b in client.messages.batches.list(limit=100):
        d = describe(b if isinstance(b, dict) else b.to_dict(mode="json"))
        if lo and _time(d["created_at"]) < lo:
            continue
        out.append(d)
    return sorted(out, key=lambda d: d["created_at"])


def fetch_all(client, download, rd: Path, since: str = "", say=print) -> dict:
    """download(batch_id, path) writes the raw result lines. Existing files are kept."""
    stats = {"downloaded": 0, "present": 0, "not_ended": 0, "gone": 0, "failed": 0}
    batches = list_batches(client, since)
    for d in batches:
        p = rd / "batches" / f"{d['id']}.jsonl"
        if p.exists():
            stats["present"] += 1
        elif d["status"] != "ended":
            stats["not_ended"] += 1
            say(f"{d['id']}: {d['status']}, skipped")
        elif d["archived"]:
            stats["gone"] += 1
            say(f"{d['id']}: results expired")
        else:
            try:
                download(d["id"], p)
                stats["downloaded"] += 1
                say(f"{d['id']}: → {p}")
            except Exception as e:  # noqa: BLE001 — one batch never stops the others
                stats["failed"] += 1
                say(f"{d['id']}: failed {e}")
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "batches.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1), encoding="utf-8")
    return stats
