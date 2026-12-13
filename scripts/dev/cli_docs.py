# SPDX-License-Identifier: Apache-2.0
"""Generate the lawlean-cli reference pages and the explainer data from `lawlean-cli schema --json`.

    python scripts/dev/cli_docs.py --write   # (re)write website/docs/assets/cli-schema.json and website/docs/docs/cli-reference/*
    python scripts/dev/cli_docs.py --check   # exit 1 when any generated file differs from what the schema gives now

The schema JSON is the only source: the reference pages, the explainer (website/docs/assets/cli-explorer.js reads
the same JSON) and the tests all derive from it, so the docs cannot drift from the CLI. The mkdocs hook
website/hooks/cli_docs_check.py runs the same check at the start of every docs build.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "website" / "docs"
SCHEMA_JSON = DOCS / "assets" / "cli-schema.json"
PAGES = DOCS / "docs" / "cli-reference"
EXPECTED_SCHEMA = "lawlean.cli-schema/v1"

TEXT = {
    "en": {
        "index_title": "Command reference",
        "index_lead": "Every command of `lawlean-cli`, generated from `lawlean-cli schema --json` "
                      "(`{schema}`): {groups} groups, {commands} commands, {options} options. "
                      "To see how a command line is put together, use the [interactive explainer](explorer.md).",
        "explorer_title": "Command explainer",
        "explorer_lead": "Pick a group, a command and options. The line updates, the tree opens the branch, and the "
                         "panel says what each token does, its type, its default and where its values come from. "
                         "Nothing here is live: the values a real run would offer come from `lawlean-cli choices`.",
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
    },
    "ko": {
        "index_title": "명령 레퍼런스",
        "index_lead": "`lawlean-cli schema --json`(`{schema}`)에서 생성한 `lawlean-cli`의 모든 명령입니다. "
                      "그룹 {groups}개, 명령 {commands}개, 옵션 {options}개를 담고 있습니다. "
                      "명령줄이 어떻게 만들어지는지는 [대화형 설명기](explorer.md)에서 볼 수 있습니다.",
        "explorer_title": "명령 설명기",
        "explorer_lead": "그룹, 명령, 옵션을 고르면 명령줄이 바뀌고 트리가 해당 가지를 열며, 오른쪽 패널에 각 토큰의 "
                         "역할, 타입, 기본값, 값의 출처가 나옵니다. 여기에는 실시간 값이 없습니다. 실제 실행에서 고를 수 있는 "
                         "값은 `lawlean-cli choices`가 알려 줍니다.",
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


def command_section(cmd: dict, lang: str, everywhere=frozenset()) -> str:
    t = TEXT[lang]
    anchor = f"{cmd['group']}-{cmd['name']}"
    lines = [f"### `{cmd['group']} {cmd['name']}` {{ #{anchor} }}", "", esc(summary_of(cmd, lang)), ""]
    meta = [f"{t['kind']}: {t['kinds'].get(cmd['kind'], cmd['kind'])}"]
    if cmd.get("resource_class"):
        meta.append(f"{t['resource']}: `{cmd['resource_class']}`")
    if cmd.get("secrets"):
        meta.append(f"{t['secrets']}: " + ", ".join(f"`{s}`" for s in cmd["secrets"]))
    lines += ["; ".join(meta), ""]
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
        lines.append(f"| {flag} | `{o['type']}` | {default_cell(o)} | {t['yes'] if o.get('required') else ''} | "
                     f"{values_cell(o, t)} | {esc(help_of(o, lang))} |")
    lines.append("")
    return "\n".join(lines)


def group_page(group: dict, commands: list[dict], lang: str, everywhere=frozenset()) -> str:
    t = TEXT[lang]
    title = group["name"] if lang == "en" else f"{GROUP_TITLE_KO.get(group['name'], group['name'])} ({group['name']})"
    out = [f"# `lawlean-cli {group['name']}`" if lang == "en" else f"# {title}", "", summary_of(group, lang), "",
           f"| {t['commands']} | {t['summary']} |", "|---|---|"]
    for c in commands:
        out.append(f"| [`{c['name']}`](#{c['group']}-{c['name']}) | {esc(summary_of(c, lang))} |")
    out.append("")
    for c in commands:
        out.append(command_section(c, lang, everywhere))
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
    out += ["", f"## {t['env_title']}", "", t["env_lead"], "", "| " + " | ".join(t["env_cols"]) + " |",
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
    return (f"---\nhide:\n  - navigation\n  - toc\n---\n\n# {t['explorer_title']}\n\n{t['explorer_lead']}\n\n"
            f"{{{{ cli-explorer }}}}\n\n<noscript>{t['jsfail']}</noscript>\n")


def generate(doc: dict) -> dict[Path, str]:
    files: dict[Path, str] = {SCHEMA_JSON: dump(doc)}
    everywhere = frozenset(e["name"] for e in doc.get("env", []) if len(e["commands"]) == len(doc["commands"]))
    for lang in ("en", "ko"):
        files[PAGES / f"index.{lang}.md"] = index_page(doc, lang)
        files[PAGES / f"explorer.{lang}.md"] = explorer_page(doc, lang)
        for g in doc["groups"]:
            cmds = [c for c in doc["commands"] if c["group"] == g["name"]]
            files[PAGES / f"{g['name']}.{lang}.md"] = group_page(g, cmds, lang, everywhere)
    return files


def stale(doc: dict | None = None) -> list[str]:
    """Paths (relative to the repository) whose committed content differs from what the schema generates now."""
    doc = doc or current_schema()
    bad = []
    for path, text in generate(doc).items():
        if not path.exists():
            bad.append(f"{path.relative_to(ROOT).as_posix()} (missing)")
        elif path == SCHEMA_JSON:
            if json.loads(path.read_text(encoding="utf-8")) != doc:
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
