# SPDX-License-Identifier: Apache-2.0
"""Stages, command names, inputs and help texts of the interpretation analyses (E1 E2 E3 E5 E6 E8 of LAWGO_ANALYSES). The
registry, the CLI and the parity table read this module; adding an item is one entry here."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Item:
    stage: str                      # stage id; `official_*` joins `pipeline official`
    command: str                    # lawlean-cli analysis <command>
    name: str                       # value of --item of scripts/interp_check.py
    module: str
    func: str
    title: str
    summary_ko: str
    needs: tuple[str, ...]          # cache targets without which the item is skipped
    params: tuple[str, ...]         # parameters besides the common ones
    graph: tuple[tuple[str, str, bool], ...]    # (artifact, producing stage, required)


L01 = "01_enumerate"
LAWS = (("laws", L01, True), ("units", L01, True))
COMMON = ("cache", "snapshot", "date", "laws", "sample", "settle")

ITEMS: tuple[Item, ...] = (
    Item("official_interp_index", "interp-index", "index", "index", "run",
         "Article-level index of interpretations (E1)", "해석례가 인용하는 조문을 단위 ID로 색인하고 건수를 셈 (E1)",
         ("expc",), ("fields", "threshold"), LAWS),
    Item("official_interp_findings", "interp-vs-findings", "findings", "findings", "run",
         "Review candidates on interpreted provisions (E2)", "검토 후보가 해석례가 있는 규정에 놓이는지 확인 (E2)",
         ("expc",), ("findings", "index", "fields", "threshold"), LAWS),
    Item("official_interp_questions", "interp-vs-questions", "questions", "questions", "run",
         "Interpretations that bear on the open questions of the review sheet (E3)",
         "검토 시트의 열린 질문마다 관련 있는 해석례 후보를 찾음 (E3)",
         ("expc",), ("questions", "top", "index", "fields"), LAWS),
    Item("official_interp_stale", "interp-stale", "stale", "stale", "run",
         "Interpretations that the law has outrun (E5)", "해석 이후 조문이 바뀌었거나 법령이 개정된 해석례 후보 (E5)",
         ("expc", "eflawList", "eflaw"), ("min_amendments", "index", "fields"), LAWS),
    Item("official_interp_bodies", "interp-bodies", "bodies", "bodies", "run",
         "Interpreting bodies against the ministries of the cited laws (E6)", "해석기관과 인용 법령 소관부처의 대조 (E6)",
         ("expc", "lawList"), ("index", "fields"), LAWS),
    Item("official_interp_bai", "interp-bai", "bai", "bai", "run",
         "Audit-office pre-consulting opinions against the provisions they cite (E8)",
         "감사원 사전컨설팅 의견이 인용하는 조문과 판단 후보 (E8)",
         ("baiPvcs",), ("fields",), LAWS),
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
    "fields": ({"type": "string"}, "Fields of an interpretation the citations are read from, comma separated; default: the case title, the question and the related-law field.",
                "인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다."),
    "threshold": ({"type": "integer", "minimum": 1}, "Interpretations that make a provision contested; default: 10.",
                  "규정을 '해석이 많음'으로 보는 해석 건수. 기본값은 10입니다."),
    "index": ({"type": "string"}, "Reuse the citations of an interpretation-index run instead of reading every interpretation again (run id or directory).",
              "모든 해석례를 다시 읽는 대신 해석 색인 실행의 인용을 다시 씁니다 (실행 ID 또는 디렉터리)."),
    "findings": ({"type": "array", "items": {"type": "string"}}, "Runs or files of review candidates to join (a check run's defects.jsonl, an analysis's rows.jsonl).",
                  "결합할 검토 후보의 실행 또는 파일 (검사 실행의 defects.jsonl, 분석의 rows.jsonl)."),
    "questions": ({"type": "string"}, "Review sheet with the open questions; default: pipa/REVIEW.md of the checkout.",
                  "열린 질문이 있는 검토 시트. 기본값은 저장소의 pipa/REVIEW.md입니다."),
    "top": ({"type": "integer", "minimum": 1}, "Candidate interpretations kept per question; default: 5.",
            "질문마다 남기는 해석례 후보 수. 기본값은 5입니다."),
    "min_amendments": ({"type": "integer", "minimum": 1}, "Amendments of a law after the interpretation that make it a candidate; default: 1.",
                        "해석 이후 법령이 이 횟수 이상 개정되면 후보로 봅니다. 기본값은 1입니다."),
}

SCRIPT = "interp_check.py"


def stages(Stage, In, Out) -> list:
    out = []
    for i in ITEMS:
        names = (*COMMON, *i.params)
        args = ["--item", i.name, "--graph", "{work_dir}", "--data", "{data_dir}", "--dest", "{work_dir}/tool", "--plain"]
        for p in names:
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(i.stage, i.title, SCRIPT, args, inputs=[In(a, st, req) for a, st, req in i.graph],
                         outputs=[Out("tool_output")], params={p: PARAMS[p][0] for p in names}))
    return out


def run_dir_params() -> dict[str, tuple[str, ...]]:
    """Parameters that name a run and reach the script as its directory."""
    return {i.stage: tuple(p for p in ("snapshot", "index", "findings") if p in (*COMMON, *i.params)) for i in ITEMS}


def skip_reason(data: Path, sid: str, params: dict) -> str | None:
    """Why `pipeline official` leaves an item out: its law.go.kr answers are not collected, or an input is not given."""
    item = BY_STAGE.get(sid)
    if item is None:
        return None
    cache = Path(params.get("cache") or Path(data) / "collection" / "lawgo-api")
    from lawlean.interp.index import current_index
    reuse = params.get("index") or (not params.get("fields") and current_index(Path(data).parent / "out" / "runs"))
    needs = tuple(t for t in item.needs if not (t == "expc" and reuse and "index" in item.params))
    missing = [t for t in needs if not any((cache / t).rglob("*.json"))]
    if missing:
        return f"no collected {', '.join(missing)} answers (run `collection lawgo-collect-all`)"
    if sid == "official_interp_findings" and not params.get("findings"):
        from lawlean.interp.findings import DEFAULT_STAGES
        cur = Path(data).parent / "out" / "current"
        if not any((cur / f"{st}.txt").is_file() for st in DEFAULT_STAGES):
            return "no --findings given and no current check or official runs to join"
    if sid == "official_interp_questions":
        from lawlean.platform import config
        if not Path(params.get("questions") or config.repo_root() / "pipa" / "REVIEW.md").is_file():
            return "no review sheet with open questions (pipa/REVIEW.md)"
    return None
