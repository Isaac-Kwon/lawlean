# SPDX-License-Identifier: Apache-2.0
"""Judge packets: statute text plus the record's reading / assumptions / Lean, nothing about the writer.

Whitelist only: `model`, `prompt_hash`, `run_id`, `chunk_id`, `repairs`, `checks`, `lineage` never enter a packet.
Packet ids are opaque (`J` + 8 hex chars of sha256(seed|unit_id|variant)), so a verdict cannot be tied to a unit
or to a mutant without the key file.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .articletext import EmptyStatuteText

RUBRIC_PATH = Path(__file__).resolve().parents[3] / "prompts" / "f6_judge" / "rubric.md"
MODEL_WORDS = re.compile(r"fable|opus|sonnet|haiku|claude|gpt|anthropic", re.I)
LEAN_KEYS = ("lean", "lean_source", "lean_text")


def _texts(v) -> list[str]:
    out = []
    for x in v or []:
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            out.append(str(x.get("text") or x.get("reading") or x.get("assumption") or json.dumps(x, ensure_ascii=False)))
    return out


def statute_text(rec: dict, texts: dict[str, str] | None) -> str | None:
    if texts and rec.get("unit_id") in texts:
        return texts[rec["unit_id"]]
    for k in ("text", "unit_text", "statute_text"):
        if rec.get(k):
            return str(rec[k])
    return None


def packet_id(seed: int, unit_id: str, variant: str = "orig") -> str:
    return "J" + hashlib.sha256(f"{seed}|{unit_id}|{variant}".encode()).hexdigest()[:8]


def make_packet(rec: dict, text: str, seed: int, variant: str = "orig") -> dict:
    lean = next((str(rec[k]) for k in LEAN_KEYS if rec.get(k)), None)
    return {
        "packet_id": packet_id(seed, rec["unit_id"], variant),
        "statute_text": text,
        "reading": _texts(rec.get("reading")),
        "assumptions": _texts(rec.get("assumptions")),
        "questions": _texts(rec.get("questions")),
        "xrefs": [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in rec.get("xrefs") or []],
        "lean": lean if lean is not None else "not recorded",
    }


def require_text(uid, text: str) -> str:
    if not text.strip():
        raise EmptyStatuteText(f"{uid}: the statute text of the packet is empty (article text must be assembled from its "
                               "항/호 children: give --texts with the units listing)")
    return text


def dedupe_records(records: list[dict]) -> tuple[list[dict], int]:
    """One record per unit_id, the last one kept (a cumulative units.jsonl repeats earlier articles), in first-seen order."""
    last = {r["unit_id"]: r for r in records}
    return list(last.values()), len(records) - len(last)


def unique_ids(packets: list[dict], key: dict) -> None:
    """Make packet ids pairwise distinct in place (re-derive a clashing id by hashing it again, never a visible suffix)."""
    seen: set[str] = set()
    for p in packets:
        pid = p["packet_id"]
        n = 0
        while pid in seen:
            n += 1
            pid = "J" + hashlib.sha256(f"{p['packet_id']}|{n}".encode()).hexdigest()[:8]
        if pid != p["packet_id"]:
            key[pid] = key.pop(p["packet_id"])
            p["packet_id"] = pid
        seen.add(pid)


def make_packets(records: list[dict], seed: int, texts: dict[str, str] | None = None,
                 hashes: dict[str, str] | None = None) -> tuple[list[dict], dict]:
    """(packets, key). Key maps packet_id to the unit and variant; it is not given to the judge.
    `hashes` (unit_id -> subtree hash recomputed from the listing) is what a record's `unit_text_hash` is compared with."""
    packets, key, warns = [], {}, []
    records, dup = dedupe_records(records)
    if dup:
        warns.append(f"{dup} duplicate records (same unit_id) dropped, last kept")
    for r in records:
        text = statute_text(r, texts)
        if text is None:
            warns.append(f"{r.get('unit_id')}: no statute text (give --texts or a `text` field); skipped")
            continue
        require_text(r["unit_id"], text)
        h = (hashes or {}).get(r["unit_id"]) or hashlib.sha256(text.encode()).hexdigest()
        if r.get("unit_text_hash") and r["unit_text_hash"] != h:
            warns.append(f"{r['unit_id']}: unit_text_hash differs from the recomputed hash of the unit text")
        p = make_packet(r, text, seed)
        if MODEL_WORDS.search(json.dumps(p, ensure_ascii=False).replace(text, "")):
            warns.append(f"{r['unit_id']}: packet body mentions a model name; check before judging")
        packets.append(p)
        key[p["packet_id"]] = {"unit_id": r["unit_id"], "variant": "orig"}
    unique_ids(packets, key)
    return packets, {"key": key, "warnings": warns}


def write_packets(out_dir: Path, packets: list[dict], keyinfo: dict, sample_info: dict, source: str) -> dict:
    """judge/packets.jsonl (to the judge), key/ (not to the judge), judge/rubric.md (copy), manifest.json."""
    out_dir = Path(out_dir)
    (out_dir / "judge").mkdir(parents=True, exist_ok=True)
    (out_dir / "key").mkdir(exist_ok=True)
    with (out_dir / "judge" / "packets.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for p in packets:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    rubric_hash = None
    if RUBRIC_PATH.exists():
        data = RUBRIC_PATH.read_bytes()
        (out_dir / "judge" / "rubric.md").write_bytes(data)
        rubric_hash = hashlib.sha256(data).hexdigest()
    (out_dir / "key" / "key.json").write_text(json.dumps(keyinfo["key"], ensure_ascii=False, indent=1), encoding="utf-8")
    man = {"step": "F6.6 judge packets", "source_records": source, "packets": len(packets), "sample": sample_info,
           "rubric_sha256": rubric_hash, "warnings": keyinfo["warnings"],
           "note": "give only judge/ to the judge; key/ stays with the orchestrator"}
    (out_dir / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man
