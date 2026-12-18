# SPDX-License-Identifier: Apache-2.0
"""Stages, command names, inputs and help texts of the officialcheck analyses (one row per item). The registry, the CLI
and the parity table read this module; adding an item is one entry here."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Item:
    stage: str                      # stage id; `official_*` joins `pipeline official`
    command: str                    # lawlean-cli analysis <command>
    name: str                       # value of --item of scripts/official_check.py
    module: str
    func: str
    title: str
    summary_ko: str
    needs: tuple[str, ...]          # cache targets without which the item is skipped
    graph: tuple[tuple[str, str, bool], ...]    # (artifact, producing stage, required)
    extra: tuple[str, ...] = ()     # names of EXTRA parameters of this item (a run it reads besides the graph)


L01, L02, L01B = "01_enumerate", "02_build_graph", "01b_enumerate_ext"
LAWS = (("laws", L01, True),)
REFS = (("laws", L01, True), ("units", L01, True), ("edges", L02, True))

ITEMS: tuple[Item, ...] = (
    Item("official_aliases", "official-aliases", "aliases", "names", "aliases",
         "Official short law names against the graph (C1)", "공식 법령 약칭 사전을 만들고 그래프의 인용과 대조 (C1)",
         ("lsAbrv",), (*REFS, ("aliases", "02a_alias_table", False))),
    Item("official_renames", "official-renames", "renames", "names", "renames",
         "Citations of old law titles (C2)", "법령의 옛 제명을 아직 인용하는 곳 (C2)", ("eflawList",), REFS),
    Item("official_term_conflicts", "official-term-conflicts", "term-conflicts", "terms", "conflicts",
         "Terms with differing official definitions (D2)", "법령용어사전에서 정의가 서로 다른 용어 (D2)", ("lstrm",), LAWS),
    Item("official_homonyms", "official-homonyms", "homonyms", "terms", "homonyms",
         "Homonyms among official definitions (D4)", "공식 정의에서 뜻이 다를 수 있는 동음이의 용어 (D4)", ("lstrm",), LAWS),
    Item("official_annex_refs", "annex-refs", "annex-refs", "annex", "annex_refs",
         "References to annex numbers that are not listed (F1)", "공식 목록에 없는 별표와 서식 번호 인용 (F1)", ("licbyl",),
         (("laws", L01, True), ("units", L01, True), *((f"{k}_{c}", L01B, False)
                                                      for k in ("docs", "units") for c in ("admrule", "ordinance")))),
)

# LG6: D1 D3 D5 D6
TERMS = (("laws", L01, True), ("terms", L02, True),
         *((f"docs_{c}", L01B, False) for c in ("admrule", "ordinance")),
         *((f"terms_{c}", "02b_ext_graph", False) for c in ("admrule", "ordinance")))
ITEMS += (
    Item("official_definitions", "official-definitions", "definitions", "definitions", "recall",
         "Recall of our definition extraction against the official dictionary (D1)",
         "법령용어사전의 정의 대비 우리 정의어 추출의 재현율 (D1)", ("lstrm",), TERMS),
    Item("official_outside_definitions", "official-outside-definitions", "outside-definitions", "definitions", "outside",
         "Terms used in a law that only other laws define (D3)", "해당 법령에는 정의가 없고 다른 법령에만 정의된 용어 (D3)",
         ("lstrm",), (("laws", L01, True), ("units", L01, True), ("terms", L02, True))),
)

ITEMS += (
    Item("official_unknown_words", "official-unknown-words", "unknown-words", "triage", "unknown_words",
         "Triage of words not found in their law (D5)", "법령에 없는 단어가 공식 법령용어인지 일상용어인지 분류 (D5)",
         ("lstrm", "dlytrmList"), LAWS, ("findings",)),
    Item("official_everyday_terms", "official-everyday-terms", "everyday-terms", "triage", "everyday_terms",
         "Everyday terms and their legal terms (D6)", "일상용어와 연결된 법령용어의 동의어 색인 (D6)", ("dlytrmList",), LAWS),
)

BY_STAGE = {i.stage: i for i in ITEMS}
BY_NAME = {i.name: i for i in ITEMS}
COMMANDS = {i.stage: ("analysis", i.command) for i in ITEMS}

# parameter -> (schema, English help, Korean help)
PARAMS = {
    "cache": ({"type": "string"}, "law.go.kr cache directory; default: data/collection/lawgo-api.",
              "law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다."),
    "snapshot": ({"type": "string"}, "Read the same cache files as an earlier run of this analysis (run id or directory).",
                 "이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리)."),
    "date": ({"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}, "Reference date, YYYY-MM-DD; default: 2026-12-09.",
             "기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다."),
    "laws": ({"type": "array", "items": {"type": "string"}}, "Restrict to these laws (uid or title).",
             "이 법령만 봅니다 (uid 또는 제명)."),
    "sample": ({"type": "integer", "minimum": 0}, "Also write this many seeded rows to sample.jsonl for hand judgement.",
               "직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드)."),
    "settle": ({"type": "number", "minimum": 0}, "Skip cache files written within this many seconds (the collector may still be writing).",
               "이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다)."),
}

# parameters of single items
EXTRA = {
    "findings": ({"type": "string"}, "Run (id or directory) or file with the grounding findings (grounding.jsonl) to triage.",
                 "분류할 근거 검사 결과(grounding.jsonl)가 있는 실행(ID 또는 디렉터리) 또는 파일입니다."),
}

SCRIPT = "official_check.py"


def stages(Stage, In, Out) -> list:
    out = []
    for i in ITEMS:
        args = ["--item", i.name, "--graph", "{work_dir}", "--data", "{data_dir}", "--dest", "{work_dir}/tool", "--plain"]
        every = {**PARAMS, **{p: EXTRA[p] for p in i.extra}}
        for p in every:
            args += ["--" + p, "{param:%s}" % p]
        s = Stage(i.stage, i.title, SCRIPT, args, inputs=[In(a, st, req) for a, st, req in i.graph],
                  outputs=[Out("tool_output")], params={p: v[0] for p, v in every.items()})
        out.append(s)
    return out


def skip_reason(data: Path, sid: str, params: dict) -> str | None:
    """Why `pipeline official` leaves an item out: its law.go.kr answers are not collected."""
    item = BY_STAGE.get(sid)
    if item is None:
        return None
    cache = Path(params.get("cache") or Path(data) / "collection" / "lawgo-api")
    if sid == "official_unknown_words" and not params.get("findings"):
        return "no findings given (pass --findings: a run or file with grounding.jsonl)"
    missing = [t for t in item.needs if not any((cache / t).rglob("*.json"))]
    return f"no collected {', '.join(missing)} answers (run `collection lawgo-collect-all`)" if missing else None
