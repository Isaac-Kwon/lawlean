# SPDX-License-Identifier: Apache-2.0
"""Chunker of the six basic codes: about 20 live 조 per chunk, cut at 편/장/절 boundaries, ordered per PLAN_F6 §7 (F6.5).

Input is the unit listing of F6.1 (rows of `units_<code>.jsonl`). A chunk is a contiguous span of articles of one code;
deleted articles sit inside the span they fall in and are listed, not counted. Cuts:
  - leaf sections (the articles with one and the same 편/장/절/관 path) are kept whole when they fit;
  - a cut happens before a leaf section when the chunk would pass `hi` (default 1.5 x target), or when the chunk has
    reached the target, or at a 편/장 boundary once the chunk holds half the target;
  - a leaf section above `hi` is split inside at article boundaries into equal parts (`cut: "inside-section"`);
  - a last chunk under a third of the target is merged into the one before when that stays within `hi`.
Order: 헌법, 민법, 형법, 민사소송법, 형사소송법, 상법 (PLAN_F6 §7); chunks of one code run in order (`after`), codes may overlap.
Chunk ids are `<ascii code>-<nnn>`. The pilot flag marks 헌법 chunks 1-2.

`state.json` (`lawlean.codes-chunks-state/v1`) holds the ordered list and the status of each chunk (pending, running, done,
failed, stale). `plan` with `resume` keeps the status of a chunk whose content is unchanged (same article ids and text hashes)
and marks a changed finished chunk `stale`; `mark` updates one chunk atomically. Nothing here starts a run.

[한국어]
여섯 기본법을 편·장·절 경계에서 조문 20개 안팎으로 끊고, state.json 에 순서와 진행 상태를 둔다. 모델은 호출하지 않는다.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from lawlean.platform import atomicio, runs

from .units import ASCII

STATE_SCHEMA = "lawlean.codes-chunks-state/v1"
ORDER = ["헌법", "민법", "형법", "민사소송법", "형사소송법", "상법"]
PILOT = {"헌법": 2}                      # first N chunks of a code are the pilot
STATUSES = ("pending", "running", "done", "failed", "stale")


def _heading_levels(path: list[str]) -> tuple:
    return tuple(p.split(" ", 1)[0] for p in path)


def articles_of(rows: list[dict]) -> list[dict]:
    """[{id, live, path, units: [unit rows]}] in file order, from the rows of one code."""
    arts: list[dict] = []
    by_id: dict[str, dict] = {}
    for r in rows:
        if r["kind"] == "article":
            a = {"id": r["unit_id"], "live": not r["deleted"], "path": r["path"], "rows": [r]}
            arts.append(a)
            by_id[r["unit_id"]] = a
        else:
            by_id[r["article_id"]]["rows"].append(r)
    return arts


def _leaf_sections(arts: list[dict]) -> list[list[dict]]:
    out: list[list[dict]] = []
    for a in arts:
        if out and _heading_levels(out[-1][0]["path"]) == _heading_levels(a["path"]):
            out[-1].append(a)
        else:
            out.append([a])
    return out


def _live(section: list[dict]) -> int:
    return sum(a["live"] for a in section)


def _boundary_depth(prev: list[dict], nxt: list[dict]) -> int:
    """Level of the first heading that differs: 1 for a 편, 2 for a 장, 3 for a 절, 4 for a 관; 5 when none does."""
    p, n = _heading_levels(prev[-1]["path"]), _heading_levels(nxt[0]["path"])
    for i in range(max(len(p), len(n))):
        a, b = (p[i] if i < len(p) else None), (n[i] if i < len(n) else None)
        if a != b:
            return {"편": 1, "장": 2, "절": 3, "관": 4}.get((a or b)[-1], 5)
    return 5


def _split_inside(section: list[dict], target: int, hi: int) -> list[list[dict]]:
    n = _live(section)
    parts = math.ceil(n / hi)
    size = math.ceil(n / parts)
    out, cur, c = [], [], 0
    for a in section:
        if a["live"] and c >= size and len(out) < parts - 1:
            out.append(cur)
            cur, c = [], 0
        cur.append(a)
        c += a["live"]
    out.append(cur)
    return out


def cut(arts: list[dict], target: int = 20) -> list[list[dict]]:
    """Spans of articles (each a list) for one code."""
    hi = int(target * 1.5)
    sections: list[list[dict]] = []
    inside: set[int] = set()
    for s in _leaf_sections(arts):
        if _live(s) > hi:
            parts = _split_inside(s, target, hi)
            inside.update(len(sections) + i for i in range(1, len(parts)))
            sections.extend(parts)
        else:
            sections.append(s)
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    cnt = 0
    for i, s in enumerate(sections):
        n = _live(s)
        if cur:
            depth = 6 if i in inside else _boundary_depth(sections[i - 1], s)
            if cnt + n > hi or cnt >= target or (depth <= 2 and cnt >= target // 2):
                chunks.append(cur)
                cur, cnt = [], 0
        cur.extend(s)
        cnt += n
    if cur:
        chunks.append(cur)
    if len(chunks) > 1 and sum(a["live"] for a in chunks[-1]) < max(1, target // 3) \
            and sum(a["live"] for c in chunks[-2:] for a in c) <= hi:
        chunks[-2:] = [chunks[-2] + chunks[-1]]
    return chunks


def content_hash(span: list[dict]) -> str:
    h = hashlib.sha256()
    for a in span:
        for r in a["rows"]:
            h.update(f"{r['unit_id']}\t{r['text_sha256']}\t{int(r['deleted'])}\t{r.get('future_tag') or ''}\n".encode("utf-8"))
    return h.hexdigest()


def plan(rows_by_code: dict[str, list[dict]], target: int = 20) -> tuple[list[dict], dict[str, list[str]]]:
    """(chunk summaries in global order, {chunk_id: unit ids}). `rows_by_code` maps code name to its listing rows."""
    chunks: list[dict] = []
    members: dict[str, list[str]] = {}
    order = 0
    for code in [c for c in ORDER if c in rows_by_code]:
        spans = cut(articles_of(rows_by_code[code]), target)
        prev = None
        for seq, span in enumerate(spans, 1):
            cid = f"{ASCII[code]}-{seq:03d}"
            live = [a for a in span if a["live"]]
            units = [r for a in span for r in a["rows"]]
            paths = []
            for a in live or span:
                for p in a["path"]:
                    if p not in paths:
                        paths.append(p)
            first_path = span[0]["path"]
            chunks.append({
                "chunk_id": cid, "code": code, "seq": seq, "order": order, "after": prev,
                "pilot": seq <= PILOT.get(code, 0),
                "first_article": span[0]["id"], "last_article": span[-1]["id"],
                "articles": len(span), "live_articles": len(live), "deleted_articles": len(span) - len(live),
                "units": len(units), "live_units": sum(not r["deleted"] for r in units),
                "future_units": sum(bool(r.get("future_tag")) for r in units),
                "chars": sum(len(r["text"]) for r in units if not r["deleted"]),
                "path": first_path, "sections": paths[:8],
                "content_sha256": content_hash(span),
                "status": "pending", "run_id": None, "updated": None,
            })
            members[cid] = [r["unit_id"] for r in units]
            prev = cid
            order += 1
    return chunks, members


def totals(chunks: list[dict]) -> dict:
    return {k: sum(c[k] for c in chunks) for k in ("articles", "live_articles", "deleted_articles", "units", "live_units", "future_units", "chars")} \
        | {"chunks": len(chunks)}


def carry(new: list[dict], old_state: dict | None) -> tuple[list[dict], list[str]]:
    """Resume: keep status, run id and time of a chunk whose content is unchanged; a changed finished chunk becomes `stale`."""
    if not old_state:
        return new, []
    old = {c["chunk_id"]: c for c in old_state.get("chunks", [])}
    for c in new:
        o = old.get(c["chunk_id"])
        if not o:
            continue
        if o["content_sha256"] == c["content_sha256"]:
            c.update(status=o["status"], run_id=o.get("run_id"), updated=o.get("updated"))
        elif o["status"] in ("done", "running"):
            c.update(status="stale", run_id=o.get("run_id"), updated=o.get("updated"))
    dropped = sorted(set(old) - {c["chunk_id"] for c in new})
    return new, dropped


def make_state(chunks: list[dict], params: dict, dropped: list[str]) -> dict:
    return {"schema": STATE_SCHEMA, "params": params, "totals": totals(chunks), "dropped": dropped, "chunks": chunks}


def read_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_state(path: Path, state: dict) -> None:
    atomicio.write_text(path, json.dumps(state, ensure_ascii=False, indent=1) + "\n")


def mark(path: Path, chunk_id: str, status: str, run_id: str | None = None) -> dict:
    """Set the status of one chunk in state.json (atomic write). `running` needs the chunks before it in its code to be done."""
    if status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    st = read_state(path)
    by = {c["chunk_id"]: c for c in st["chunks"]}
    if chunk_id not in by:
        raise KeyError(f"no chunk {chunk_id}")
    c = by[chunk_id]
    if status == "running" and c["after"] and by[c["after"]]["status"] != "done":
        raise ValueError(f"{chunk_id} runs after {c['after']}, which is {by[c['after']]['status']}")
    c.update(status=status, updated=runs.now())
    if run_id:
        c["run_id"] = run_id
    st["totals"] = totals(st["chunks"])
    write_state(path, st)
    return c


def next_chunks(state: dict, n: int = 6) -> list[dict]:
    """Up to `n` chunks that can start: pending (or stale) and the chunk before it in its code is done."""
    by = {c["chunk_id"]: c for c in state["chunks"]}
    ready = [c for c in state["chunks"] if c["status"] in ("pending", "stale") and (not c["after"] or by[c["after"]]["status"] == "done")]
    return ready[:n]
