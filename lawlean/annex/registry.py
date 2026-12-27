# SPDX-License-Identifier: Apache-2.0
"""The stages of this package (N4, N5a): registry entries, artifacts, commands and why a pipeline step cannot run.

lawlean/platform/stages.py calls `stages(Stage, In, Out)`; the hooks follow lawlean/official_net/registry.py."""
from __future__ import annotations

from pathlib import Path

from lawlean.official_net import registry as _net

FILES = ("rows.jsonl", "summary.json", "README.md", "snapshot.jsonl", "sample.jsonl", "steps/")
L01, L01B = "01_enumerate", "01b_enumerate_ext"

# stage id -> (title, script, command, cache targets it needs, extra inputs [(artifact, stage, required)], parameters)
ITEMS = {
    "annex_sanction_tables": ("Sanction-standard annex tables: amounts against the statute's ceiling, cited articles",
                              "annex_sanction_tables.py", "annex-sanction-tables", ("licbyl",),
                              (("units", L01, True),), ("files", "sanctions", "census", "laws", "sample")),
    "annex_ordinance_fines": ("Ordinance fines above the 1,000만원 ceiling, in the text and the annexes",
                              "annex_ordinance_fines.py", "annex-ordinance-fines", ("ordinbyl",),
                              (("docs_ordinance", L01B, True), ("units_ordinance", L01B, True)),
                              ("files", "cap", "laws", "sample")),
}
DOC = {
    "annex_sanction_tables": ("Violation rows of the 과태료·과징금 부과기준 and 행정처분기준 annexes, with amounts, cited articles and the "
                              "statute's ceiling; extraction success per file format.",
                              "과태료·과징금 부과기준과 행정처분기준 별표의 위반 행, 금액, 인용 조문, 법률상 상한과 파일 형식별 추출 성공."),
    "annex_ordinance_fines": ("Ordinance fine clauses and annex amounts above the 1,000만원 ceiling of 지방자치법 제34조, Hangul numerals included.",
                              "지방자치법 제34조의 1,000만원 상한을 넘는 조례 본문·별표의 과태료 금액(한글 숫자 포함)."),
}
PARAMS = {
    "files": {"type": "string", "description": "Directory of the collected annex files; default: <law.go.kr cache>/files."},
    "sanctions": {"type": "string", "description": "Run id of an extract_rules run, or a sanctions.jsonl path: adds the ceiling check."},
    "census": {"type": "integer", "minimum": 0,
               "description": "Also try this many seeded annex files of every list (laws, rules, ordinances) and count the readable ones per format."},
    "cap": {"type": "integer", "minimum": 1, "description": "Ceiling in won; default 10,000,000 (Local Autonomy Act, article 34)."},
    "snapshot": _net.PARAMS["snapshot"], "laws": _net.PARAMS["laws"], "sample": {
        "type": "integer", "minimum": 0, "description": "Rows per class written to sample.jsonl for hand judgement (default 30)."},
}
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}
RUN_DIR_PARAMS = {"annex_sanction_tables": ("snapshot", "sanctions"), "annex_ordinance_fines": ("snapshot",)}

# ---- AX: the pinned annexes themselves (fetch -> text -> typed tables -> check) -----------------------------
RESULT = ("rows.jsonl", "summary.json", "README.md", "snapshot.jsonl", "steps/")      # sample.jsonl: only with --sample
L02 = "02_build_graph"
ART.update({"annex_fetch": ("annex_fetch.json",), "annex_text": ("annexes.jsonl",) + RESULT,
            "annex_tables": ("annex_tables.jsonl",) + RESULT,
            "annex_rules": ("annex_rules.jsonl", "model_checks.jsonl", "model_controls.jsonl") + RESULT,
            "annex_ceilings": ("annex_ceilings.jsonl",) + RESULT,
            "annex_calc": ("calc_answers.jsonl",) + RESULT, "annex_check": ("cells.jsonl",) + RESULT})
_TEXT = {"annex_fetch": ("Missing files of the pinned annexes, fetched from the pinned links.",
                         "고정 말뭉치 별표 가운데 수집본에 없는 파일을 고정 링크에서 받은 결과."),
         "annex_text": ("Every pinned annex with its article, source file, paragraphs and tables.",
                        "고정 말뭉치의 모든 별표: 소속 조문, 원본 파일, 문단과 표."),
         "annex_tables": ("Annex tables with header rows, row keys, exact values, units, ranges and rules.",
                          "별표의 표: 머리행, 행 키, 정확한 값, 단위, 범위, 일반기준·비고."),
         "annex_rules": ("Rules read from the general rules and remarks of the annexes by fixed patterns, unread text kept.",
                         "별표의 일반기준·비고에서 정해진 패턴으로 읽은 규칙과 읽지 못한 문장."),
         "annex_ceilings": ("The statutory maximum behind every article reference of the annex general rules, with its sentence, or why not.",
                            "별표의 일반기준이 조문으로만 가리키는 법정 상한과 근거 문장, 또는 확정하지 못한 이유."),
         "annex_calc": ("Queries answered from the annex tables and general rules: a value, a range, a passage of the annex in its own words or a refusal with its reason.",
                        "별표의 표와 일반기준으로 질의에 답한 결과: 값, 범위, 별표의 글 그대로의 대목, 또는 이유를 적은 거절."),
         "annex_check": ("A seeded sample of typed annex cells to check against the files.",
                         "원본과 대조할 타입 붙인 별표 칸의 시드 표본.")}
DOC.update(_TEXT)
ARTIFACT_DOC.update(_TEXT)
STAGE_COMMANDS.update({sid: ("analysis", sid.replace("_", "-")) for sid in _TEXT})
RUN_DIR_PARAMS.update({"annex_text": ("snapshot",)})
FILES_PARAM = PARAMS["files"]
AX_PARAMS = {
    "queries": {"type": "string", "description": "Queries file (JSON lines) to answer from the annex tables; without it the cells are counted."},
    "workers": {"type": "integer", "minimum": 1, "description": "Reader processes (default: up to 8)."},
    "annexes": {"type": "integer", "minimum": 1, "description": "Annexes to sample (default 60)."},
    "cells": {"type": "integer", "minimum": 1, "description": "Typed value cells per sampled annex (default 5)."},
    "dry_run": {"type": "boolean", "description": "Count the missing files only; no request."},
    "include_deleted": {"type": "boolean", "description": "Also fetch annexes the pinned title says are deleted."},
    "fetch_workers": {"type": "integer", "minimum": 1, "maximum": 2, "description": "Download workers, 1 or 2."},
    "gap": {"type": "number", "minimum": 0.5, "description": "Pause of each worker between downloads, 0.5 s or more."},
    "limit": {"type": "integer", "minimum": 0, "description": "Stop after this many requests (0: all)."},
    "retries": {"type": "integer", "minimum": 0, "description": "How many times a failed request is tried again."},
    "retry_failed": {"type": "boolean", "description": "Ask again for items that failed for a permanent cause."},
    "reading": {"type": "array", "items": {"type": "string"},
                "description": "Run ids of model readings of unread annex sentences whose records are added."},
}

# script options the stages fill or do not use, with the reason (read by lawlean/platform/parity.py)
MANAGED = {
    "annex_fetch": {"--runs": "the outputs go to the run directory (--dest)",
                    "--no-tui": "runs never draw a TUI (--plain is passed by the stage)"},
    "annex_tables": {"--snapshot": "reads annexes.jsonl only, no cache file"},
    "annex_rules": {"--snapshot": "reads annex_tables.jsonl and annexes.jsonl only, no cache file"},
    "annex_ceilings": {"--snapshot": "reads annex_rules.jsonl, annex_tables.jsonl and the stage 01 files, no cache answer"},
    "annex_calc": {"--snapshot": "reads annex_tables.jsonl, annex_rules.jsonl, annex_ceilings.jsonl, annexes.jsonl and "
                                 "the queries file, "
                                 "no cache answer"},
    "annex_check": {"--snapshot": "reads the annex files the input rows name, no cache answer",
                    "--laws": "the sample is drawn from the input rows; narrow the annex_tables run instead",
                    "--sample": "the sample size is set with annexes and cells"},
}


def _opt(params: dict) -> list[str]:
    return [x for name in params for x in ("--" + name.replace("_", "-"), "{param:%s}" % name)]


def _ax_stages(Stage, In, Out) -> list:
    common = ["--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}", "--runs", "{runs_dir}", "--plain"]
    scope = {p: PARAMS[p] for p in ("laws", "sample")}
    text = {"files": FILES_PARAM, "workers": AX_PARAMS["workers"], **scope, "snapshot": PARAMS["snapshot"]}
    calc = {"queries": AX_PARAMS["queries"], **scope}
    check = {"files": FILES_PARAM, "annexes": AX_PARAMS["annexes"], "cells": AX_PARAMS["cells"]}
    fetch = {"workers": AX_PARAMS["fetch_workers"], "gap": AX_PARAMS["gap"], "limit": AX_PARAMS["limit"],
             "retries": AX_PARAMS["retries"]}
    return [
        Stage("annex_fetch", "Fetch the pinned annex files the collection does not hold", "annex_fetch.py",
              ["--corpus", "{corpus:legalize-kr}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
               "{bool:dry_run:--dry-run}", "{bool:include_deleted:--include-deleted}",
               "{bool:retry_failed:--retry-failed}", *_opt(fetch), "--plain"],
              outputs=[Out("annex_fetch")], corpora=("legalize-kr",), resource_class="io", resumable=True,
              params={"dry_run": AX_PARAMS["dry_run"], "include_deleted": AX_PARAMS["include_deleted"],
                      "retry_failed": AX_PARAMS["retry_failed"], **fetch}),
        Stage("annex_text", "Text and tables of every pinned annex", "annex_text.py",
              ["--units", "{work_dir}", "--graph", "{work_dir}", "--corpus", "{corpus:legalize-kr}", *common, *_opt(text)],
              inputs=[In("laws", L01), In("units", L01), In("edges", L02)], corpora=("legalize-kr",),
              outputs=[Out("annex_text"), Out("view", optional=True)], params=text),
        Stage("annex_tables", "Typed tables of the annexes", "annex_tables.py",
              ["--text", "{work_dir}", "--units", "{work_dir}", *common, *_opt(scope)],
              inputs=[In("annex_text", "annex_text")], outputs=[Out("annex_tables"), Out("view", optional=True)],
              params=scope),
        Stage("annex_rules", "Rules of the annexes' general rules and remarks", "annex_rules.py",
              ["--tables", "{work_dir}", "--text", "{work_dir}", "--units", "{work_dir}", *common,
               *_opt({**scope, "reading": AX_PARAMS["reading"]})],
              inputs=[In("annex_tables", "annex_tables"), In("annex_text", "annex_text")],
              outputs=[Out("annex_rules"), Out("view", optional=True)],
              params={**scope, "reading": AX_PARAMS["reading"]}),
        Stage("annex_ceilings", "Statutory maxima named by the annexes", "annex_ceilings.py",
              ["--rules", "{work_dir}", "--tables", "{work_dir}", "--units", "{work_dir}", *common, *_opt(scope)],
              inputs=[In("annex_rules", "annex_rules"), In("annex_tables", "annex_tables"), In("laws", L01),
                      In("units", L01)],
              outputs=[Out("annex_ceilings"), Out("view", optional=True)], params=scope),
        Stage("annex_calc", "Lookups and calculations on the annex tables", "annex_calc.py",
              ["--tables", "{work_dir}", "--rules", "{work_dir}", "--ceilings", "{work_dir}", "--text", "{work_dir}",
               "--units", "{work_dir}",
               *common, *_opt(calc)],
              inputs=[In("annex_tables", "annex_tables"), In("annex_rules", "annex_rules", False),
                      In("annex_ceilings", "annex_ceilings", False), In("annex_text", "annex_text", False)],
              outputs=[Out("annex_calc"), Out("view", optional=True)], params=calc),
        Stage("annex_check", "Sampled annex cells for checking", "annex_check.py",
              ["--tables", "{work_dir}", "--units", "{work_dir}", *common, *_opt(check)],
              inputs=[In("annex_tables", "annex_tables")], outputs=[Out("annex_check"), Out("view", optional=True)],
              params=check),
    ]


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, inputs, params) in ITEMS.items():
        args = ["--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
                "--runs", "{runs_dir}", "--plain"]
        for p in (*params, "snapshot"):
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(sid, title, script, args,
                         inputs=[In("laws", L01), *[In(a, st, req) for a, st, req in inputs]],
                         outputs=[Out(sid), Out("view", optional=True)],
                         params={p: PARAMS[p] for p in (*params, "snapshot")}))
    return out + _ax_stages(Stage, In, Out)


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data it reads is not there)."""
    if sid in ("annex_fetch", "annex_text"):
        cache = Path(cfg.data, "collection", "lawgo-api")
        if not any((cache / "licbyl").rglob("*.json")):
            return "not collected: licbyl"
        if sid == "annex_text" and not (cache / "files").is_dir() and not params.get("files"):
            return "no annex files under data/collection/lawgo-api/files"
        return None
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).rglob("*.json"))]
    if missing:
        return "not collected: " + ", ".join(missing)
    if not (cache / "files").is_dir() and not params.get("files"):
        return "no annex files under data/collection/lawgo-api/files"
    return None
