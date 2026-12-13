# SPDX-License-Identifier: Apache-2.0
"""The example in prompts/task_sym.md is well-formed and cannot pass as an answer about a real article."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PROMPT = (ROOT / "prompts" / "task_sym.md").read_text(encoding="utf-8")
EXAMPLE = json.loads(PROMPT.split("### 예")[1].split("```")[1])


def trial():
    spec = importlib.util.spec_from_file_location("sym_trial_prompt", ROOT / "scripts" / "sym_trial.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(mod, norm):
    answer = {"vocab": [], "norms": [copy.deepcopy(norm)], "sanctions": [], "deemings": []}
    return mod.check(answer, "L000001.A1", [{"slot": "N1"}], [], "L000001",
                     {"norms": [], "sanctions": [], "deemings": []})[1]


def test_no_real_actor_in_the_instructions():
    for word in ("개인정보처리자", "정보주체", "보호위원회", "통지갈음조치", "유출"):
        assert word not in PROMPT


def test_example_parses_and_is_rejected_as_an_answer():
    mod = trial()
    errs = check(mod, EXAMPLE)
    assert len(errs) == 1 and "예제_" in errs[0]        # nothing else is wrong with it
    renamed = json.loads(json.dumps(EXAMPLE, ensure_ascii=False).replace("예제_", ""))
    assert check(mod, renamed) == []
