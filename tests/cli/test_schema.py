# SPDX-License-Identifier: Apache-2.0
"""The command schema: complete, documented, deterministic, and every option can be chosen."""
import json
import re

import pytest
from jsonschema import Draft202012Validator

from lawlean.cli import groups, inventory, providers, schema
from lawlean.cli.main import build_parser, main
from lawlean.platform import config, executor, stages, tools

HANGUL = re.compile("[\u3131-\u318e\uac00-\ud7a3]")

DOC_SCHEMA = {
    "type": "object", "required": ["schema", "groups", "providers", "commands"],
    "properties": {"schema": {"const": schema.SCHEMA}, "commands": {"type": "array", "items": {
        "type": "object", "required": ["id", "group", "name", "kind", "summary", "description", "examples", "options"],
        "properties": {"kind": {"enum": ["stage", "tool", "native"]}, "summary": {"type": "string", "minLength": 8},
                       "options": {"type": "array", "items": {"type": "object", "required": [
                           "name", "flags", "aliases", "type", "required", "default", "help", "provider",
                           "provider_where", "free_text"], "properties": {
                           "type": {"enum": ["string", "integer", "number", "boolean", "path"]},
                           "help": {"type": "string", "minLength": 8}}}}}}}},
}


def test_document_validates_and_every_option_has_help():
    doc = schema.document()
    Draft202012Validator(DOC_SCHEMA).validate(doc)
    for c in doc["commands"]:
        assert c["summary"] and c["description"] and c["examples"], c["id"]
        for o in c["options"]:
            assert o["help"].strip(), (c["id"], o["name"])
            assert not HANGUL.search(o["help"]), (c["id"], o["name"], "English help holds Korean text; use help_ko")
            if "help_ko" in o:
                assert not re.search("남습니다|붙습니다", o["help_ko"])


def test_every_option_is_chosen_by_a_provider_or_declared_free_text():
    for c in schema.commands():
        for o in c.options:
            assert o.provider or o.free_text, (c.id, o.name)
            assert not (o.provider and o.free_text), (c.id, o.name)
            if o.provider and o.provider not in ("enum",):
                assert o.provider in providers.PROVIDERS, (c.id, o.name, o.provider)
            if o.provider == "enum":
                assert o.choices, (c.id, o.name)
            assert o.provider_where, (c.id, o.name)


def test_document_is_deterministic_and_has_no_live_values(ws):
    a = json.dumps(schema.document(), sort_keys=True, ensure_ascii=False)
    schema._built = None
    b = json.dumps(schema.document(), sort_keys=True, ensure_ascii=False)
    assert a == b
    for needle in ("C:\\", "C:/", "/Users/", "/home/", "localhost", "127.0.0.1", "msgbatch_", "sk-ant"):
        assert needle not in a, needle
    assert not re.search(r"\b\d{8}-\d{6}-", a), "a run id in the schema"


def test_schema_json_command(capsys):
    assert main(["schema", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["schema"] == schema.SCHEMA and len(doc["commands"]) >= 80


def test_unique_ids_and_known_targets():
    ids = [c.id for c in schema.commands()]
    assert len(ids) == len(set(ids))
    for c in schema.commands():
        if c.kind != "native":
            assert c.target in stages.BY_ID, c.id
        assert c.group in schema.GROUPS


def absent_ml(spec) -> bool:
    """True for the one error that is allowed: the optional lawlean_ml package is not importable here."""
    err = spec.get("error", "") if isinstance(spec, dict) else ""
    return "lawlean_ml" in err and ("ModuleNotFoundError" in err or "ImportError" in err or "No module" in err)


def test_tool_specs_snapshot_is_current():
    """The snapshot of the scripts' own argparse definitions must equal a fresh read (regenerate with
    ``python -m lawlean.platform.tools --regen``)."""
    fresh, saved = tools.regenerate(), tools.load_specs()
    # The ml package (absent on CI) reads as an error entry and is skipped; every other error fails.
    # Never depend on a sibling checkout.
    ok = {k for k, v in fresh.items() if not absent_ml(v)}
    # any other error is a failure, so it must differ from the snapshot, which holds no errors
    assert not [k for k, v in fresh.items() if isinstance(v, dict) and "error" in v and k not in ok]
    assert ok, "no target could be introspected"
    assert {k: fresh[k] for k in ok} == {k: saved[k] for k in ok}
    assert set(fresh) == set(saved)


@pytest.mark.parametrize("cmd", schema.commands(), ids=lambda c: c.id)
def test_help_and_choices_for_every_command(cmd, ws, capsys):
    with pytest.raises(SystemExit) as e:
        main([cmd.group, cmd.name, "--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    assert cmd.summary.split()[0] in out
    for o in cmd.options:
        assert main(["choices", cmd.group, cmd.name, o.name]) == 0, (cmd.id, o.name)
        capsys.readouterr()
        res = groups.resolve_choices(config.load(), cmd.group, cmd.name, o.name)
        assert res["provider"] == o.provider
        if o.provider == "enum":
            assert [i["value"] for i in res["items"]] == [str(x) for x in o.choices]
        if o.free_text:
            assert res["items"] == []


def test_inventory_has_nothing_missing():
    t = inventory.totals()
    assert t["missing"] == 0 and t["covered"] >= 100
    commands = {c.id for c in schema.commands()}
    for r in inventory.rows():
        if r["status"] == "covered":
            assert r["command"].split(" ")[0] in commands, r


def test_old_stage_commands_still_parse():
    ap = build_parser()
    a = ap.parse_args(["run", "01_enumerate", "--law", "L1", "--set", "only=x"])
    assert a.stage == "01_enumerate"
    a = ap.parse_args(["jobs", "submit", "13_sym_run", "--yes", "--law", "L1"])
    assert a.yes
    assert ap.parse_args(["stages", "ls"]).sub == "ls"


def test_inventory_lists_every_script_and_entry_point_of_the_checkout():
    root = config.repo_root()
    listed = {r["source"] for r in inventory.rows()}
    files = [p.relative_to(root).as_posix() for pat in ("scripts/*.py", "scripts/*.sh", "scripts/dev/*.py",
                                                       "scripts/dev/*.ps1", "scripts/dev/*.sh") for p in root.glob(pat)]
    mains = [p.relative_to(root).as_posix() for p in (root / "lawlean").rglob("*.py")
             if "if __name__ == \"__main__\"" in p.read_text(encoding="utf-8")]
    for f in files + mains:
        assert f in listed or f.replace("/__main__.py", ".py") in listed, f"{f} is not in the inventory"


def test_every_registry_stage_has_a_command():
    """A stage added to the registry must get a command (STAGE_COMMANDS in cli/schema.py)."""
    missing = [s.id for s in stages.STAGES if s.kind == "stage" and s.id not in schema.STAGE_COMMANDS]
    assert not missing, missing


def test_python_dash_m_lawlean_cli():
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-m", "lawlean.cli", "--version"], capture_output=True, text=True,
                       cwd=config.repo_root(), env={**__import__("os").environ, "PYTHONUTF8": "1"})
    assert r.returncode == 0 and "lawlean-cli" in r.stdout


def test_every_group_command_and_option_has_korean_text():
    doc = schema.document()
    hangul = schema.HANGUL
    for g in doc["groups"]:
        assert hangul.search(g["summary_ko"]), g["name"]
    for c in doc["commands"]:
        assert hangul.search(c["summary_ko"]), c["id"]
        assert hangul.search(c["description_ko"]), c["id"]
        assert "{S}" not in c["description_ko"], c["id"]
        for o in c["options"]:
            assert hangul.search(o.get("help_ko", "")), (c["id"], o["name"])
    for text in [g["summary_ko"] for g in doc["groups"]] + [c["description_ko"] for c in doc["commands"]] + [
            o["help_ko"] for c in doc["commands"] for o in c["options"]]:
        assert "남습니다" not in text and "붙습니다" not in text


def test_korean_schema_json_is_deterministic():
    import json
    first = json.dumps(schema.document(), ensure_ascii=False, sort_keys=True)
    schema._built = None
    assert json.dumps(schema.document(), ensure_ascii=False, sort_keys=True) == first


def test_korean_fields_hold_no_run_of_english_words():
    import re
    run = schema.ENGLISH_RUN      # four English words, however they are separated (spaces, commas, underscores, slashes)
    strip = re.compile(r"`[^`]*`|--[\w-]+|\S+\.\w+|\S*/\S*|<[^>]*>")
    doc = schema.document()
    texts = [g["summary_ko"] for g in doc["groups"]]
    for c in doc["commands"]:
        texts += [c["summary_ko"], c["description_ko"]] + [o["help_ko"] for o in c["options"]]
    bad = [t for t in texts if run.search(strip.sub("", t))]
    assert not bad, bad[:5]
    # identifiers are written as code, in English and Korean
    plain = [t for t in texts + [c["summary"] for c in doc["commands"]] + [c["description"] for c in doc["commands"]]
             + [o["help"] for c in doc["commands"] for o in c["options"]] if schema.IDENT_LIST.search(t)]
    assert not plain, plain[:5]


def test_mixed_english_and_korean_script_help_is_not_taken_as_korean():
    assert schema.english("no live dashboard, plain progress lines (실시간 화면 끄기)") == ("", "")
    assert schema.english("거대 SCC 에서 허브를 하나씩 빼 볼 횟수") == ("", "거대 SCC 에서 허브를 하나씩 빼 볼 횟수")
    assert schema.english("Plain English") == ("Plain English", "")
    # a path with underscores and an apostrophe must not hide the English words
    assert schema.english("don't write out/bench/bench_<stamp>.log (로그 파일 끄기)") == ("", "")


def test_run_arguments_of_the_reader_and_survey_commands_have_run_pickers():
    for cid, names in {"analysis.reader-bundle": ("analyses", "extract_rules", "ccourt"),
                       "analysis.reader-impact": ("analyses",), "analysis.reader-obligations": ("analyses", "extract_rules"),
                       "analysis.survey-network": ("analyses",), "analysis.survey-delegation-scope": ("rules",)}.items():
        g, n = cid.split(".")
        cmd = schema.find(g, n)
        for name in names:
            assert cmd.option(name).provider == "runs", (cid, name)


def test_enumerate_and_build_take_workers():
    for g, n in (("collection", "enumerate"), ("graph", "build")):
        o = schema.find(g, n).option("workers")
        assert o.type == "integer" and o.help and o.help_ko
