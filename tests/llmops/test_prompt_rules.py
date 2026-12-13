# SPDX-License-Identifier: Apache-2.0
"""The norm-kind rules of prompts/task_sym.md (SP11): the prompt still renders, every example is a real quote of the
pinned corpus, and a run's runlog records the prompt hash."""
import hashlib
import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
PROMPT = (ROOT / "prompts" / "task_sym.md").read_text(encoding="utf-8")
RULES = PROMPT.split("### 규범 종류(kind) 정하기")[1].split("### 식 문법")[0]
KINDS = ("obligation", "prohibition", "permission", "power", "right", "deeming", "presumption", "constitutive",
         "declaration")
CORPUS = next((p for p in (ROOT.parent / "data" / "legalize-kr" / "kr", ROOT.parents[1] / "data" / "legalize-kr" / "kr")
               if p.is_dir()), None)
# law named in the rule line → file in the corpus
LAWS = {"형법": "형법", "도로교통법": "도로교통법", "독점규제 및 공정거래에 관한 법률": "독점규제및공정거래에관한법률",
        "관세법": "관세법", "국가공무원법": "국가공무원법", "민법": "민법", "민사소송법": "민사소송법",
        "정부조직법": "정부조직법", "대한민국헌법": "대한민국헌법"}


def test_rules_render_in_the_prompt_builder():
    spec = importlib.util.spec_from_file_location("sym_trial_rules", ROOT / "scripts" / "sym_trial.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    user = PROMPT.replace("{lexicon}", mod.lexicon_text([])).replace("{packet}", "[조문] 제1조 …")
    assert "{lexicon}" not in user and "{packet}" not in user
    assert user.index("### 규범 종류(kind) 정하기") < user.index("### 식 문법") < user.index("### 예 ")
    assert user.index("### 어휘 목록") > user.index("### 예 ")        # the candidates block is inserted here
    for k in KINDS:
        assert k in RULES
    assert "과태료" in RULES and "skip:\"sanction\"" in RULES


def test_examples_are_corpus_quotes():
    if CORPUS is None:
        pytest.skip("corpus not available")
    n = 0
    for line in RULES.splitlines():
        m = re.match(r'\s+- "(.+?)" \((.+?) 제(\d+조(?:의\d+)?)', line)
        if not m:
            continue
        quote, law, art = m.groups()
        folder = CORPUS / LAWS[law]
        text = "".join(re.sub(r"\s+", " ", f.read_text(encoding="utf-8")) for f in folder.glob("*.md"))
        # a quote may skip words with "…": every piece must occur, in order
        at = 0
        for piece in [x.strip() for x in quote.split("…") if x.strip()]:
            piece = re.sub(r"\s+", " ", piece)
            at = text.find(piece, at)
            assert at >= 0, f"{law} 제{art}: {piece!r} not in the corpus"
        n += 1
    assert n >= 18


def test_runlog_records_prompt_hash(tmp_path):
    from lawlean.llm import runlog
    rl = runlog.RunLog(tmp_path, "sym", type("C", (), {"model": "m", "backend": "b", "host": ""})())
    files = rl.record_prompts([ROOT / "prompts" / "task_sym.md", ROOT / "prompts" / "nonexistent.md"], ROOT)
    assert files == {"prompts/task_sym.md": hashlib.sha256((ROOT / "prompts" / "task_sym.md").read_bytes()).hexdigest()}
    rl.write(final=True)
    import json
    run = json.loads(next(tmp_path.glob("sym_2*.json")).read_text(encoding="utf-8"))
    assert run["prompts"] == files and len(run["prompt_hash"]) == 64
    summary = json.loads((tmp_path / "sym_summary.json").read_text(encoding="utf-8"))
    assert summary["runs"][0]["prompt_hash"] == run["prompt_hash"]
