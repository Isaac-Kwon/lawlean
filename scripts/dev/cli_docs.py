# SPDX-License-Identifier: Apache-2.0
"""Generate the lawlean-cli reference pages and the explainer data from `lawlean-cli schema --json`.

    python scripts/dev/cli_docs.py --write   # (re)write website/docs/assets/cli-schema.json, command-flow.json and website/docs/docs/cli-reference/*
    python scripts/dev/cli_docs.py --check   # exit 1 when any generated file differs from what the schema gives now

The schema JSON is the only source: the reference pages, the explainer (website/docs/assets/cli-explorer.js reads
the same JSON) and the tests all derive from it, so the docs cannot drift from the CLI. The mkdocs hook
website/hooks/cli_docs_check.py runs the same check at the start of every docs build.
"""
from __future__ import annotations

import argparse
import functools
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "website" / "docs"
SCHEMA_JSON = DOCS / "assets" / "cli-schema.json"
FLOW_JSON = DOCS / "assets" / "command-flow.json"
COMMON_JSON = DOCS / "assets" / "common-options.json"
SCRIPTS_FIXTURE = ROOT / "tests" / "docs" / "fixtures" / "flow_expected_scripts.json"
PLANS_FIXTURE = ROOT / "tests" / "docs" / "fixtures" / "flow_expected_plans.json"
# An option is common when the same name, flags, type and help text appear on at least this many commands of at least this
# many groups. Both numbers are tested (tests/docs): the rule is the only definition, there is no list of names.
COMMON_MIN_COMMANDS = 8
COMMON_MIN_GROUPS = 3
PAGES = DOCS / "docs" / "cli-reference"
EXPECTED_SCHEMA = "lawlean.cli-schema/v1"

TEXT = {
    "en": {
        "index_title": "Command reference",
        "index_lead": "Every command of `lawlean-cli`, generated from `lawlean-cli schema --json` "
                      "(`{schema}`): {groups} groups, {commands} commands, {options} options. "
                      "To see how a command line is put together, use the [interactive explainer](explorer.md); "
                      "to see what each command reads and writes, use the [command flow](command-flow.md).",
        "explorer_title": "Command explainer",
        "explorer_lead": "Pick a group, a command and options. The line updates, the tree opens the branch, and the "
                         "panel says what each token does, its type, its default and where its values come from. "
                         "Nothing here is live: the values a real run would offer come from `lawlean-cli choices`. "
                         "To see what a command reads, what it writes and what has to run before it, use the [command flow](command-flow.md).",
        "groups": "Groups", "group": "Group", "commands": "Commands", "summary": "Summary", "kind": "Kind",
        "usage": "Usage", "examples": "Examples", "options": "Options", "no_options": "This command has no options.",
        "option": "Option", "type": "Type", "default": "Default", "required": "Required", "values": "Values",
        "meaning": "Meaning", "yes": "yes", "no": "no", "repeatable": "repeatable", "positional": "positional",
        "file": "accepts `@file`", "free": "free {kind}", "from": "from `{provider}`", "one_of": "one of",
        "resource": "Resource class", "secrets": "Secrets read", "providers": "Choice providers",
        "providers_lead": "A provider lists the valid values of an option from the real state of the workspace. "
                          "Their values are not part of the schema.",
        "provider": "Provider", "where": "Where the values come from",
        "kinds": {"stage": "stage (writes a run with a manifest)", "tool": "tool (a script behind one command)",
                  "native": "native (implemented in the CLI)"},
        "alias": "also", "switch": "switch",
        "env_title": "Environment variables", "env_command": "Environment",
        "env_lead": "Every environment variable lawlean reads. Keys are secrets: no value is shown or kept anywhere. "
                    "`lawlean-cli env` prints this table with the current values. Scope: `user` is set by a "
                    "person on purpose, `system` is set by the OS or the terminal, `internal` is set by lawlean for "
                    "the processes it starts, `dev` is read only by tests and developer tools.",
        "env_cols": ["Variable", "Scope", "Type", "Default", "Meaning", "When unset", "Commands"],
        "env_secret": "secret", "env_all": "all", "env_none": "none (entry point)",
        "jsfail": "The explainer needs JavaScript. The reference pages list the same commands and options.",
        "flow_title": "Command flow",
        "flow_lead": "What goes into a command, what comes out, what has to run first and what you can run next. Pick a command: "
                     "the commands that must run before it stand on the left, the ones it enables on the right, and each link "
                     "names the artifact that passes between them. The data is generated from the stage registry and the CLI "
                     "schema (`{flow}`): {nodes} commands, {edges} links. To get somewhere, pick \"Plan a goal\": a command or an output "
                     "artifact. The page lists the commands to run, in a valid order, as shell lines and as a job list for the "
                     "daemon; where an artifact can be made by several commands, you choose. `lawlean-cli flow plan <goal>` makes the same plan "
                     "on the command line (`--submit` sends it to the daemon as one plan). Commands whose inputs or outputs the "
                     "code does not declare are listed at the end of the page.",
        "flow_jsfail": "The command flow needs JavaScript. The reference pages list the same commands and options.",
        "flow_link": "Command flow",
        "gaps_title": "What the code does not declare",
        "gaps_lead": "These are gaps in the declarations, not edges the diagram could draw. A link appears only when the "
                     "stage registry or an option of the CLI schema names the artifact or the producing stage.",
        "gap_tool_outputs": "Tools write their files to `tool/` in the run directory and declare no artifact of their own "
                            "({n} commands): {names}.",
        "gap_tool_inputs": "Tools with no option that selects an earlier run, so no declared input ({n} commands): {names}.",
        "gap_run_inputs": "Options that accept any run, without naming the artifact or the stage ({n} commands): {names}.",
        "gap_unproduced": "Inputs whose artifact no registered stage outputs: {names}.",
        "gap_none": "none",
        "common": "common",
        "common_lead": "Options marked *common* behave the same on every command that has them: the name, flags, type and help "
                       "text are identical on at least {n} commands of at least {g} groups "
                       "(`{file}`: {count} options).",
    },
    "ko": {
        "index_title": "명령 레퍼런스",
        "index_lead": "`lawlean-cli schema --json`(`{schema}`)에서 생성한 `lawlean-cli`의 모든 명령입니다. "
                      "그룹 {groups}개, 명령 {commands}개, 옵션 {options}개를 담고 있습니다. "
                      "명령줄이 어떻게 만들어지는지는 [대화형 설명기](explorer.md)에서, 명령이 무엇을 읽고 쓰는지는 [명령 흐름](command-flow.md)에서 볼 수 있습니다.",
        "explorer_title": "명령 설명기",
        "explorer_lead": "그룹, 명령, 옵션을 고르면 명령줄이 바뀌고 트리가 해당 가지를 열며, 오른쪽 패널에 각 토큰의 "
                         "역할, 타입, 기본값, 값의 출처가 나옵니다. 여기에는 실시간 값이 없습니다. 실제 실행에서 고를 수 있는 "
                         "값은 `lawlean-cli choices`가 알려 줍니다. 명령이 무엇을 읽고 쓰는지, 먼저 무엇을 실행해야 하는지는 [명령 흐름](command-flow.md)에서 볼 수 있습니다.",
        "groups": "그룹", "group": "그룹", "commands": "명령", "summary": "요약", "kind": "종류",
        "usage": "사용법", "examples": "예시", "options": "옵션", "no_options": "이 명령에는 옵션이 없습니다.",
        "option": "옵션", "type": "타입", "default": "기본값", "required": "필수", "values": "값",
        "meaning": "설명", "yes": "예", "no": "아니오", "repeatable": "반복 가능", "positional": "위치 인자",
        "file": "`@파일` 가능", "free": "자유 입력 ({kind})", "from": "`{provider}`에서", "one_of": "다음 중 하나",
        "resource": "자원 등급", "secrets": "읽는 비밀값", "providers": "선택지 제공자",
        "providers_lead": "제공자는 작업 공간의 실제 상태에서 옵션의 유효한 값을 나열합니다. 그 값은 스키마에 들어 있지 않습니다.",
        "provider": "제공자", "where": "값의 출처",
        "kinds": {"stage": "단계 (manifest가 있는 실행을 만듦)", "tool": "도구 (명령 하나 뒤의 스크립트)",
                  "native": "내장 (CLI 안에 구현)"},
        "alias": "별칭", "switch": "켜고 끄는 스위치",
        "env_title": "환경 변수", "env_command": "환경 변수",
        "env_lead": "lawlean이 읽는 모든 환경 변수입니다. 키는 비밀값이라 어디에도 값을 보여 주거나 남기지 않습니다. "
                    "`lawlean-cli env`는 현재 값과 함께 이 표를 출력합니다. 범위: `user`는 사람이 "
                    "직접 정하는 값, `system`은 운영체제나 터미널이 설정하는 값, `internal`은 lawlean이 하위 프로세스에 "
                    "설정하는 값, `dev`는 테스트와 개발 도구만 읽는 값입니다.",
        "env_cols": ["변수", "범위", "타입", "기본값", "설명", "설정하지 않으면", "명령"],
        "env_secret": "비밀값", "env_all": "전체", "env_none": "없음 (진입점)",
        "jsfail": "설명기에는 JavaScript가 필요합니다. 레퍼런스 쪽은 같은 명령과 옵션을 표로 보여 줍니다.",
        "flow_title": "명령 흐름",
        "flow_lead": "명령에 무엇이 들어가고 무엇이 나오는지, 먼저 실행해야 하는 명령은 무엇이고 그다음에 실행할 수 있는 명령은 "
                     "무엇인지 보여 줍니다. 명령을 고르면 먼저 실행해야 하는 명령이 왼쪽에, 그 명령이 가능하게 하는 명령이 "
                     "오른쪽에 놓이고, 각 연결선에는 둘 사이를 오가는 산출물 이름이 적힙니다. 데이터는 단계 레지스트리와 CLI "
                     "스키마(`{flow}`)에서 생성합니다. 명령 {nodes}개, 연결 {edges}개입니다. 목표에 이르려면 \"목표 계획\"에서 명령이나 출력 산출물을 "
                     "고르세요. 실행할 명령을 올바른 순서로 셸 명령줄과 데몬용 작업 목록으로 보여 주며, 산출물을 만드는 명령이 "
                     "여럿이면 직접 고릅니다. 명령줄에서는 `lawlean-cli flow plan <목표>`가 같은 계획을 만들고, `--submit`을 주면 데몬에 계획 하나로 "
                     "보냅니다. 코드가 입력이나 출력을 선언하지 않은 명령은 페이지 끝에 모아 둡니다.",
        "flow_jsfail": "명령 흐름에는 JavaScript가 필요합니다. 레퍼런스 쪽은 같은 명령과 옵션을 표로 보여 줍니다.",
        "flow_link": "명령 흐름",
        "gaps_title": "코드가 선언하지 않은 것",
        "gaps_lead": "선언이 빠진 곳이며, 다이어그램이 그릴 수 있는 연결선이 아닙니다. 단계 레지스트리나 CLI 스키마의 옵션이 "
                     "산출물이나 만드는 단계를 이름으로 밝힌 경우에만 연결선이 생깁니다.",
        "gap_tool_outputs": "도구는 파일을 실행 디렉터리의 `tool/`에 쓰고 자기만의 산출물을 선언하지 않습니다 (명령 {n}개): {names}.",
        "gap_tool_inputs": "앞선 실행을 고르는 옵션이 없어 선언된 입력이 없는 도구 (명령 {n}개): {names}.",
        "gap_run_inputs": "산출물이나 단계를 밝히지 않고 아무 실행이나 받는 옵션 (명령 {n}개): {names}.",
        "gap_unproduced": "어떤 등록 단계도 출력하지 않는 산출물을 입력으로 쓰는 곳: {names}.",
        "gap_none": "없음",
        "common": "공통",
        "common_lead": "*공통*으로 표시한 옵션은 이를 가진 모든 명령에서 똑같이 동작합니다. 이름, 플래그, 타입, 도움말이 같은 옵션이 "
                       "{g}개 이상의 그룹에 걸쳐 명령 {n}개 이상에 있는 경우입니다 (`{file}`: 옵션 {count}개).",
    },
}
GROUP_TITLE_KO = {"collection": "수집", "graph": "그래프", "analysis": "분석", "llm": "LLM", "quality": "품질",
                  "lean": "Lean", "export": "내보내기", "ml": "ML", "pipeline": "파이프라인"}


def current_schema() -> dict:
    env_py = __import__("os").environ.get("LAWLEAN_PYTHON") or sys.executable
    out = subprocess.run([env_py, "-m", "lawlean.cli", "schema", "--json"], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", check=True,
                         env={**__import__("os").environ, "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT)})
    doc = json.loads(out.stdout)
    if doc.get("schema") != EXPECTED_SCHEMA:
        raise SystemExit(f"unexpected schema version {doc.get('schema')!r}, the docs are written for {EXPECTED_SCHEMA}")
    return doc


@functools.lru_cache(maxsize=4)
def _flow_of(text: str) -> dict:
    env_py = __import__("os").environ.get("LAWLEAN_PYTHON") or sys.executable
    out = subprocess.run([env_py, str(ROOT / "scripts" / "dev" / "cli_flow.py")], cwd=ROOT, input=text, capture_output=True,
                         text=True, encoding="utf-8", check=True,
                         env={**__import__("os").environ, "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT)})
    return json.loads(out.stdout)


def current_flow(doc: dict) -> dict:
    """The command-flow data (scripts/dev/cli_flow.py) for this schema: producers, consumers and artifacts, from the code."""
    return _flow_of(json.dumps(doc, ensure_ascii=False, sort_keys=True))["flow"]


def current_plans(doc: dict) -> dict:
    """The expected plans of a few goals (lawlean.cli.flow.expected_plans): the fixture the page and the CLI are tested against."""
    return _flow_of(json.dumps(doc, ensure_ascii=False, sort_keys=True))["plans"]


def current_scripts(doc: dict) -> dict:
    """The scripts of the expected goals (lawlean.cli.flowplan.expected_scripts): the fixture the page's script builder is tested against."""
    return _flow_of(json.dumps(doc, ensure_ascii=False, sort_keys=True))["scripts"]


def _option_key(o: dict) -> tuple:
    return (o["name"], tuple(o["flags"]), o["type"], bool(o.get("positional")), o.get("help") or "")


def common_options(doc: dict) -> dict:
    """Options that behave the same on many commands (rule: COMMON_MIN_COMMANDS commands in COMMON_MIN_GROUPS groups)."""
    seen: dict[tuple, dict] = {}
    for c in doc["commands"]:
        for o in c["options"]:
            e = seen.setdefault(_option_key(o), {"name": o["name"], "flags": list(o["flags"]), "type": o["type"],
                                                 "positional": bool(o.get("positional")), "help": o.get("help") or "",
                                                 "help_ko": o.get("help_ko") or "", "commands": [], "groups": set()})
            e["commands"].append(c["id"])
            e["groups"].add(c["group"])
    keep = [e for e in seen.values()
            if len(e["commands"]) >= COMMON_MIN_COMMANDS and len(e["groups"]) >= COMMON_MIN_GROUPS]
    for e in keep:
        e["groups"] = sorted(e["groups"])
    keep.sort(key=lambda e: (-len(e["commands"]), e["name"], e["help"]))
    return {"schema": "lawlean.common-options/v1",
            "rule": {"min_commands": COMMON_MIN_COMMANDS, "min_groups": COMMON_MIN_GROUPS,
                     "same": ["name", "flags", "type", "positional", "help"]},
            "total_commands": len(doc["commands"]), "options": keep}


def common_set(common: dict) -> frozenset:
    return frozenset((cid, e["name"]) for e in common["options"] for cid in e["commands"])


def dump(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def esc(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def help_of(option: dict, lang: str) -> str:
    if lang == "ko" and option.get("help_ko"):
        return option["help_ko"]
    return option.get("help") or ""


def pick(item: dict, key: str, lang: str) -> str:
    """The text of ``key`` in the language of the page (Korean falls back to English)."""
    return (lang == "ko" and item.get(key + "_ko")) or item.get(key) or ""


def summary_of(item: dict, lang: str) -> str:
    """Group or command summary; the Korean page uses summary_ko when the schema has it, else the English text."""
    if lang == "ko" and item.get("summary_ko"):
        return item["summary_ko"]
    return item["summary"]


def values_cell(option: dict, t: dict) -> str:
    parts = []
    if option.get("choices"):
        parts.append(t["one_of"] + " " + ", ".join(f"`{c}`" for c in option["choices"]))
    elif option.get("provider") == "boolean":
        parts.append(t["switch"])
    elif option.get("provider") and option["provider"] != "enum":
        parts.append(t["from"].format(provider=option["provider"]))
    elif option.get("free_text"):
        parts.append(t["free"].format(kind=option.get("free_text_kind") or "text"))
    if option.get("accepts_file"):
        parts.append(t["file"])
    return "; ".join(parts)


def default_cell(option: dict) -> str:
    d = option.get("default")
    if d is None or d == "":
        return ""
    return f"`{esc(json.dumps(d, ensure_ascii=False) if not isinstance(d, str) else d)}`"


def command_section(cmd: dict, lang: str, everywhere=frozenset(), common=frozenset()) -> str:
    t = TEXT[lang]
    anchor = f"{cmd['group']}-{cmd['name']}"
    lines = [f"### `{cmd['group']} {cmd['name']}` {{ #{anchor} }}", "", esc(summary_of(cmd, lang)), ""]
    meta = [f"{t['kind']}: {t['kinds'].get(cmd['kind'], cmd['kind'])}"]
    if cmd.get("resource_class"):
        meta.append(f"{t['resource']}: `{cmd['resource_class']}`")
    if cmd.get("secrets"):
        meta.append(f"{t['secrets']}: " + ", ".join(f"`{s}`" for s in cmd["secrets"]))
    lines += ["; ".join(meta), ""]
    lines += [f"<a href=\"../command-flow/#{cmd['id']}\">{t['flow_link']}</a>", ""]
    description = cmd.get("description_ko") if lang == "ko" and cmd.get("description_ko") else cmd.get("description")
    if description and description.strip() != summary_of(cmd, lang).strip() and description.strip() != cmd["summary"].strip():
        lines += [description.strip(), ""]
    own = [n for n in cmd.get("env", []) if n not in everywhere]
    if own:
        lines += [f"{t['env_command']}: " + ", ".join(f"`{n}`" for n in own), ""]
    if cmd.get("examples"):
        lines += [f"**{t['examples']}**", "", "```bash", *cmd["examples"], "```", ""]
    opts = cmd.get("options") or []
    if not opts:
        lines += [f"*{t['no_options']}*", ""]
        return "\n".join(lines)
    lines += [f"| {t['option']} | {t['type']} | {t['default']} | {t['required']} | {t['values']} | {t['meaning']} |",
              "|---|---|---|---|---|---|"]
    for o in opts:
        flag = "`" + " ".join(o["flags"] + o.get("aliases", [])) + "`"
        if o.get("positional"):
            flag += f" ({t['positional']})"
        if o.get("multiple"):
            flag += f" ({t['repeatable']})"
        if (cmd["id"], o["name"]) in common:
            flag += f" ({t['common']})"
        lines.append(f"| {flag} | `{o['type']}` | {default_cell(o)} | {t['yes'] if o.get('required') else ''} | "
                     f"{values_cell(o, t)} | {esc(help_of(o, lang))} |")
    lines.append("")
    return "\n".join(lines)


def group_page(group: dict, commands: list[dict], lang: str, everywhere=frozenset(), common=frozenset()) -> str:
    t = TEXT[lang]
    title = group["name"] if lang == "en" else f"{GROUP_TITLE_KO.get(group['name'], group['name'])} ({group['name']})"
    out = [f"# `lawlean-cli {group['name']}`" if lang == "en" else f"# {title}", "", summary_of(group, lang), "",
           f"| {t['commands']} | {t['summary']} |", "|---|---|"]
    for c in commands:
        out.append(f"| [`{c['name']}`](#{c['group']}-{c['name']}) | {esc(summary_of(c, lang))} |")
    out.append("")
    for c in commands:
        out.append(command_section(c, lang, everywhere, common))
    return "\n".join(out)


def index_page(doc: dict, lang: str) -> str:
    t = TEXT[lang]
    n_opts = sum(len(c["options"]) for c in doc["commands"])
    out = [f"# {t['index_title']}", "",
           t["index_lead"].format(schema=doc["schema"], groups=len(doc["groups"]), commands=len(doc["commands"]),
                                  options=n_opts), "",
           f"| {t['group']} | {t['commands']} | {t['summary']} |", "|---|---|---|"]
    for g in doc["groups"]:
        n = sum(1 for c in doc["commands"] if c["group"] == g["name"])
        out.append(f"| [`{g['name']}`]({g['name']}.md) | {n} | {esc(summary_of(g, lang))} |")
    shared = common_options(doc)
    out += ["", t["common_lead"].format(n=COMMON_MIN_COMMANDS, g=COMMON_MIN_GROUPS, file="common-options.json",
                                          count=len(shared["options"])), ""]
    out += [f"## {t['env_title']}", "", t["env_lead"], "", "| " + " | ".join(t["env_cols"]) + " |",
            "|" + "---|" * len(t["env_cols"])]
    total = len(doc["commands"])
    for e in doc.get("env", []):
        used = (t["env_all"] if len(e["commands"]) == total else
                ", ".join(f"`{c}`" for c in e["commands"]) if 0 < len(e["commands"]) <= 3 else
                f"{len(e['commands'])}" if e["commands"] else t["env_none"])
        default = t["env_secret"] if e["secret"] else (f"`{esc(e['default'])}`" if e.get("default") else "")
        kind = "`" + (" | ".join(e["allowed"]) if e.get("allowed") else e["type"]) + "`"
        out.append(f"| `{e['name']}` | {e['scope']} | {kind} | {default} | {esc(pick(e, 'summary', lang))} | "
                   f"{esc(pick(e, 'when_unset', lang))} | {used} |")
    out += ["", f"## {t['providers']}", "", t["providers_lead"], "", f"| {t['provider']} | {t['where']} |", "|---|---|"]
    for p in doc["providers"]:
        out.append(f"| `{p['name']}` | {esc(p['where'])} |")
    out.append("")
    return "\n".join(out)


def explorer_page(doc: dict, lang: str) -> str:
    t = TEXT[lang]
    return (f"---\nhide:\n  - toc\n---\n\n# {t['explorer_title']}\n\n{t['explorer_lead']}\n\n"
            f"{{{{ cli-explorer }}}}\n\n<noscript>{t['jsfail']}</noscript>\n")


def flow_page(doc: dict, flow: dict, lang: str) -> str:
    t = TEXT[lang]
    names = {c["id"]: c for c in doc["commands"]}

    def listing(ids):
        return ", ".join(f"`{i}`" for i in ids)

    g = flow["gaps"]
    out = [f"---\nhide:\n  - toc\n---\n\n# {t['flow_title']}\n",
           t["flow_lead"].format(flow="command-flow.json", nodes=len(flow["nodes"]), edges=len(flow["edges"])), "",
           "{{ cli-flow }}", "", f"<noscript>{t['flow_jsfail']}</noscript>", "", f"## {t['gaps_title']}", "", t["gaps_lead"], "",
           "- " + t["gap_tool_outputs"].format(n=len(g["tool_outputs"]), names=listing(g["tool_outputs"])),
           "- " + t["gap_tool_inputs"].format(n=len(g["tool_inputs"]), names=listing(g["tool_inputs"])),
           "- " + t["gap_run_inputs"].format(n=len(g["run_inputs_unspecified"]),
                                              names=", ".join(f"`{x['command']}` ({', '.join(f'`{o}`' for o in x['options'])})"
                                                              for x in g["run_inputs_unspecified"])),
           "- " + t["gap_unproduced"].format(names=", ".join(f"`{x}`" for x in g["unproduced_artifacts"]) or t["gap_none"]), ""]
    assert all(i in names for i in g["tool_outputs"])
    return "\n".join(out)


def generate(doc: dict, flow: dict | None = None) -> dict[Path, str]:
    flow = flow or current_flow(doc)
    common = common_options(doc)
    shared = common_set(common)
    files: dict[Path, str] = {SCHEMA_JSON: dump(doc), FLOW_JSON: dump(flow), COMMON_JSON: dump(common),
                                PLANS_FIXTURE: dump(current_plans(doc)), SCRIPTS_FIXTURE: dump(current_scripts(doc))}
    everywhere = frozenset(e["name"] for e in doc.get("env", []) if len(e["commands"]) == len(doc["commands"]))
    for lang in ("en", "ko"):
        files[PAGES / f"index.{lang}.md"] = index_page(doc, lang)
        files[PAGES / f"explorer.{lang}.md"] = explorer_page(doc, lang)
        files[PAGES / f"command-flow.{lang}.md"] = flow_page(doc, flow, lang)
        for g in doc["groups"]:
            cmds = [c for c in doc["commands"] if c["group"] == g["name"]]
            files[PAGES / f"{g['name']}.{lang}.md"] = group_page(g, cmds, lang, everywhere, shared)
    return files


def stale(doc: dict | None = None) -> list[str]:
    """Paths (relative to the repository) whose committed content differs from what the schema generates now."""
    doc = doc or current_schema()
    bad = [f"no description (en and ko): {x}" for x in current_flow(doc)["gaps"]["undescribed"]]
    for path, text in generate(doc).items():
        if not path.exists():
            bad.append(f"{path.relative_to(ROOT).as_posix()} (missing)")
        elif path.suffix == ".json":
            if json.loads(path.read_text(encoding="utf-8")) != json.loads(text):
                bad.append(path.relative_to(ROOT).as_posix())
        elif path.read_text(encoding="utf-8") != text:
            bad.append(path.relative_to(ROOT).as_posix())
    existing = {p for p in PAGES.glob("*.md")} if PAGES.exists() else set()
    for extra in sorted(existing - set(generate(doc))):
        bad.append(f"{extra.relative_to(ROOT).as_posix()} (not generated any more)")
    return bad


def write(doc: dict) -> list[Path]:
    files = generate(doc)
    PAGES.mkdir(parents=True, exist_ok=True)
    for old in PAGES.glob("*.md"):
        if old not in files:
            old.unlink()
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return sorted(files)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write the schema JSON and the reference pages")
    mode.add_argument("--check", action="store_true", help="fail when a generated file is stale")
    args = ap.parse_args(argv)
    doc = current_schema()
    if args.write:
        missing = current_flow(doc)["gaps"]["undescribed"]
        if missing:
            print("no description (en and ko), add it to ARTIFACT_DOC in lawlean/platform/stages.py or the schema summary: "
                  + ", ".join(missing), file=sys.stderr)
            return 1
        paths = write(doc)
        print(f"wrote {len(paths)} files: {len(doc['commands'])} commands, "
              f"{sum(len(c['options']) for c in doc['commands'])} options")
        return 0
    bad = stale(doc)
    for b in bad:
        print("stale:", b, file=sys.stderr)
    if bad:
        print("run: python scripts/dev/cli_docs.py --write", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
