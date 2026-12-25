# SPDX-License-Identifier: Apache-2.0
"""The label hint of the sym prompt: the default prompt is unchanged (hash), the hint is opt-in, draft rows need their
own opt-in, and a run directory holds one prompt version."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from lawlean.annot import corpus, readings
from lawlean.export import provenance
from lawlean.llmops import labelhints
from lawlean.platform import partial, stages
from tests.llmops.test_perlaw import pipeline_out, run13

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "prompts"
# sha256 of prompts/task_sym.md as committed (LF). A change of this prompt is a new version: the existing answers were
# produced with this text.
TASK_SYM_SHA256 = "a7aba5758ef536f2db198a90d8bd8f137f15094176fabe5a8e2e41fa8a4be4df"
TEXT = "사업자는 기록을 보존하여야 한다."          # every article of tests.llmops.test_perlaw.pipeline_out
ART = {"kind": "article", "num": 1, "branch": 0, "children": [], "text": TEXT}


def rec(value="regulated_party_duty", phrase="보존하여야 한다", uid="L000001.A1", rid="x:1"):
    a = TEXT.index(phrase)
    return {"id": rid, "uid": uid, "start": a, "end": a + len(phrase), "span_text": phrase,
            "text_sha256": corpus.text_sha256(TEXT), "codebook": "hs5-obligation", "labels": {"sense": value},
            "tier": "silver", "facets": {"function": "rule", "frame": ["main"],
                                         "bearer": {"type": "private_person_or_business", "span": None}},
            "lineage": {"source": "hs5", "copied_from": None}}


@pytest.fixture
def records(tmp_path):
    p = tmp_path / "records.jsonl"
    p.write_text(json.dumps(rec(), ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def test_default_prompt_is_byte_identical():
    raw = (PROMPTS / "task_sym.md").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(raw).hexdigest() == TASK_SYM_SHA256
    assert labelhints.build_template(PROMPTS) == raw.decode("utf-8")
    with_labels = labelhints.build_template(PROMPTS, labels=True)
    assert labelhints.VERSION in with_labels and "{lexicon}" in with_labels and "{packet}" in with_labels
    assert with_labels.replace((PROMPTS / labelhints.FRAGMENT).read_text(encoding="utf-8"), "") == raw.decode("utf-8")


def all_draft_table(path):
    """The reading table with every row turned back into a draft (no decided row, no date)."""
    out = []
    for ln in readings.TABLE.read_text(encoding="utf-8").splitlines():
        cells = ln.split("\t")
        if len(cells) == len(readings.COLUMNS) and cells[9] == "decided":
            cells[9], cells[-1] = "draft", ""
        out.append("\t".join(cells))
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def test_draft_rows_need_the_opt_in(records, tmp_path):
    assert labelhints.Hints.load(records).block("L000001", ART) == ("", [])          # a draft row is not shown
    with pytest.raises(readings.DraftError):                                        # nothing to show at all
        labelhints.Hints.load(records, all_draft_table(tmp_path / "drafts.tsv"))
    hints = labelhints.Hints.load(records, drafts=True)
    assert len(hints.info["review_sha256"]) == 64
    text, ids = hints.block("L000001", ART)
    assert ids == ["x:1"] and '- N1 "보존하여야 한다"' in text and "읽기: duty" in text and "kind obligation" in text
    assert "원문의 행위 부정: 없음" in text and "private_person_or_business" in text


def test_a_decided_row_needs_no_opt_in_and_draft_rows_stay_out(records, tmp_path):
    lines = readings.TABLE.read_text(encoding="utf-8").splitlines()
    decided = [ln.replace("\tdraft\t", "\tdecided\t") + "2026-01-01"
               if ln.startswith("hs5-obligation\tregulated_party_duty\t") else ln for ln in lines]
    table = tmp_path / "readings.tsv"
    table.write_text("\n".join(decided) + "\n", encoding="utf-8")
    assert labelhints.Hints.load(records, table).block("L000001", ART)[1] == ["x:1"]
    records.write_text(json.dumps(rec("authority_procedure_step"), ensure_ascii=False) + "\n", encoding="utf-8")
    assert labelhints.Hints.load(records, table).block("L000001", ART) == ("", [])


def test_changed_text_and_unlabelled_article_give_no_section(records):
    h = labelhints.Hints.load(records, drafts=True)
    assert h.block("L000001", dict(ART, text="다른 문장이어야 한다.")) == ("", [])
    assert h.block("L000002", ART) == ("", [])


def test_one_run_holds_one_prompt_version(tmp_path):
    info = {"version": labelhints.VERSION, "records_sha256": "a"}
    assert labelhints.check_resume(tmp_path, info) == ""
    (tmp_path / "answers.jsonl").write_text("{}\n", encoding="utf-8")
    assert labelhints.check_resume(tmp_path, info) == ""
    assert "other label hints" in labelhints.check_resume(tmp_path, dict(info, records_sha256="b"))
    assert "other label hints" in labelhints.check_resume(tmp_path, None)
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "batch_state.json").write_text("{}", encoding="utf-8")
    assert "without label hints" in labelhints.check_resume(plain, info)
    assert labelhints.check_resume(plain, None) == "" and not (plain / labelhints.STATE).exists()


def test_sym_run_requests(records, tmp_path):
    """--dump-requests (no network): without the option the request is what it was; with it the table is added."""
    out = tmp_path / "out"
    pipeline_out(out)
    plain = run13(out, tmp_path / "plain")
    hinted = run13(out, tmp_path / "hinted", "--label-hints", str(records), "--label-drafts")
    tmpl = (PROMPTS / "task_sym.md").read_text(encoding="utf-8")
    fixed = (PROMPTS / "system_base.md").read_text(encoding="utf-8") + "\n\n" + tmpl[:tmpl.index("### 어휘 목록")].rstrip() + "\n"
    text = lambda r: json.dumps(r["params"], ensure_ascii=False)                                     # noqa: E731
    assert all(r["params"]["system"][0]["text"] == fixed for r in plain) and not any("라벨" in text(r) for r in plain)
    by = {r["key"]: r for r in hinted}
    assert labelhints.VERSION in by["L000001.A1"]["params"]["system"][0]["text"]
    assert "[절 라벨 표] " in json.dumps(by["L000001.A1"]["params"]["messages"], ensure_ascii=False)
    assert "[절 라벨 표] " not in json.dumps(by["L000001.A2"]["params"]["messages"], ensure_ascii=False)
    unhinted = {r["key"]: r["params"]["messages"] for r in plain}
    assert by["L000001.A2"]["params"]["messages"] == unhinted["L000001.A2"]


def test_sym_run_refuses_draft_hints_without_opt_in(records, tmp_path):
    out = tmp_path / "out"
    pipeline_out(out)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "13_sym_run.py"), "--out", str(out), "--run-dir",
                        str(tmp_path / "rd"), "--label-hints", str(records), "--label-table",
                        str(all_draft_table(tmp_path / "drafts.tsv")), "--dump-requests", str(tmp_path / "r.jsonl")],
                       capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode != 0 and "--label-drafts" in r.stderr


def test_a_run_with_hints_records_the_fragment_hash(tmp_path):
    """The stage manifest and the export lineage list the hint fragment only for a run made with hints."""
    def names(params):
        run = SimpleNamespace(stage="13_sym_run", m={"params": params})
        return {f["path"].rsplit("/", 1)[1]: f["sha256"] for f in partial.model_record(run, tmp_path, {})["prompt_files"]}

    plain, hinted = names({}), names({"label_hints": "some-run"})
    assert set(hinted) - set(plain) == {labelhints.FRAGMENT}
    assert hinted[labelhints.FRAGMENT] == hashlib.sha256((PROMPTS / labelhints.FRAGMENT).read_bytes()).hexdigest()
    assert provenance._sym_prompts(tmp_path) == ["prompts/system_base.md", "prompts/task_sym.md"]
    (tmp_path / labelhints.STATE).write_text("{}", encoding="utf-8")
    assert provenance._sym_prompts(tmp_path)[-1] == f"prompts/{labelhints.FRAGMENT}"


def test_a_stage_run_reaches_the_hint_options():
    stage = stages.get("13_sym_run")
    assert {"label_hints", "label_table", "label_drafts"} <= set(stage.params)
    assert "{bool:label_drafts:--label-drafts}" in stage.args and "--label-hints" in stage.args
