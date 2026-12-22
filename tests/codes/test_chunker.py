# SPDX-License-Identifier: Apache-2.0
"""F6.5: chunker of the six basic codes (lawlean/codes/chunker.py, scripts/codes_chunks.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lawlean.codes import chunker, units  # noqa: E402
from lawlean.quality import runio  # noqa: E402

REPO = runio.workspace() / "data" / "legalize-kr"
needs_corpus = pytest.mark.skipif(not (REPO / "kr").is_dir(), reason="pinned legalize-kr corpus not checked out")


def synthetic(code="헌법", sizes=((("제1장 a",), 12), (("제2장 b",), 12), (("제3장 c",), 70), (("제4장 d",), 3)), deleted_every=7) -> list[dict]:
    rows, n = [], 0
    for path, k in sizes:
        for _ in range(k):
            n += 1
            uid = f"L000001.A{n}"
            dele = n % deleted_every == 0
            rows.append({"unit_id": uid, "kind": "article", "article_id": uid, "path": list(path), "deleted": dele,
                         "text": "x" * 10, "text_sha256": f"{n:064x}", "future_tag": None})
            rows.append({"unit_id": uid + ".P1", "kind": "paragraph", "article_id": uid, "path": list(path), "deleted": dele,
                         "text": "y", "text_sha256": f"{n + 1000:064x}", "future_tag": None})
    return rows


def test_cut_is_contiguous_complete_and_bounded():
    rows = synthetic()
    chunks, members = chunker.plan({"헌법": rows})
    assert [u for c in chunks for u in members[c["chunk_id"]]] == [r["unit_id"] for r in rows]       # every unit once, in order
    assert all(c["live_articles"] <= 30 for c in chunks)
    assert sum(c["live_articles"] for c in chunks) == sum(1 for r in rows if r["kind"] == "article" and not r["deleted"])
    assert [c["chunk_id"] for c in chunks] == [f"constitution-{i:03d}" for i in range(1, len(chunks) + 1)]
    assert chunks[0]["after"] is None and chunks[1]["after"] == "constitution-001"


def test_cuts_at_chapter_boundaries_and_splits_big_chapter_evenly():
    chunks, members = chunker.plan({"헌법": synthetic(deleted_every=10 ** 6)})
    firsts = [c["path"] for c in chunks]
    assert firsts[0] == ["제1장 a"] and ["제2장 b"] in firsts and ["제4장 d"] not in firsts[1:2]
    big = [c for c in chunks if c["path"] == ["제3장 c"]]
    assert len(big) >= 2 and all(c["live_articles"] <= 30 for c in big)
    assert max(c["live_articles"] for c in big) - min(c["live_articles"] for c in big) <= 2     # equal parts
    assert chunks[-1]["live_articles"] >= 6                                                      # the 3-article tail is merged


def test_order_follows_plan_section_7():
    rows = {c: synthetic(c) for c in ("상법", "헌법", "형사소송법", "민법")}
    chunks, _ = chunker.plan(rows)
    seen = []
    for c in chunks:
        if c["code"] not in seen:
            seen.append(c["code"])
    assert seen == ["헌법", "민법", "형사소송법", "상법"]
    assert [c["order"] for c in chunks] == list(range(len(chunks)))
    assert sum(c["pilot"] for c in chunks) == 2 and all(c["code"] == "헌법" for c in chunks if c["pilot"])


def test_resume_keeps_status_and_marks_changed_chunks_stale(tmp_path):
    rows = synthetic()
    chunks, members = chunker.plan({"헌법": rows})
    path = tmp_path / "state.json"
    chunker.write_state(path, chunker.make_state(chunks, {}, []))
    chunker.mark(path, "constitution-001", "running", "20261222-000000-x")
    chunker.mark(path, "constitution-001", "done", "20261222-000000-x")
    chunker.mark(path, "constitution-002", "running")
    with pytest.raises(ValueError):
        chunker.mark(path, "constitution-004", "running")           # runs after constitution-003, which is pending
    with pytest.raises(ValueError):
        chunker.mark(path, "constitution-001", "finished")
    old = chunker.read_state(path)
    rows[30]["text_sha256"] = "f" * 64                                # an article of the second chunk changes
    new, _ = chunker.plan({"헌법": rows})
    new, dropped = chunker.carry(new, old)
    by = {c["chunk_id"]: c for c in new}
    assert by["constitution-001"]["status"] == "done" and by["constitution-001"]["run_id"] == "20261222-000000-x"
    changed = [c for c in new if c["status"] == "stale"]
    assert len(changed) == 1 and changed[0]["chunk_id"] == "constitution-002" and not dropped
    ready = chunker.next_chunks(chunker.make_state(new, {}, []))
    assert [c["chunk_id"] for c in ready][:1] == ["constitution-002"]       # stale chunk after a done one may restart


@needs_corpus
def test_all_six_codes_sum_to_the_unit_counts(tmp_path, capsys):
    import codes_chunks
    out = tmp_path / "run"
    assert codes_chunks.main(["plan", "--plain", "--out", str(out)]) == 0
    st = json.loads((out / "state.json").read_text(encoding="utf-8"))
    t = st["totals"]
    print(json.dumps(t, ensure_ascii=False), {k: sum(c["live_articles"] for c in st["chunks"] if c["code"] == k) for k in units.CODES})
    assert (t["articles"], t["live_articles"], t["deleted_articles"]) == (4059, 3921, 138)       # PLAN_F6 §2 / F6.1
    assert t["units"] == 10350 and t["live_units"] == 10151
    assert [c["code"] for c in st["chunks"]][0] == "헌법" and st["chunks"][-1]["code"] == "상법"
    assert all(c["live_articles"] <= 30 for c in st["chunks"]) and 190 <= t["chunks"] <= 215
    ids = [u for line in (out / "chunks.jsonl").read_text(encoding="utf-8").splitlines() for u in json.loads(line)["unit_ids"]]
    assert len(ids) == len(set(ids)) == t["units"]
    # rerun with --resume keeps a marked chunk
    codes_chunks.main(["mark", "--state", str(out / "state.json"), "--chunk", "constitution-001", "--status", "done", "--run-id", "20261222-000000-x"])
    assert codes_chunks.main(["plan", "--plain", "--out", str(out), "--resume"]) == 0
    st2 = json.loads((out / "state.json").read_text(encoding="utf-8"))
    assert st2["chunks"][0]["status"] == "done" and [c["content_sha256"] for c in st2["chunks"]] == [c["content_sha256"] for c in st["chunks"]]
    man = json.loads((out / "codes_manifest.json").read_text(encoding="utf-8"))
    assert man["resumed"] is True and man["params"]["corpus_pin"] == "430ea6e88c58155121b8e0ea48b900a0a425aac3"
