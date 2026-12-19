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
    return out


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data it reads is not there)."""
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).rglob("*.json"))]
    if missing:
        return "not collected: " + ", ".join(missing)
    if not (cache / "files").is_dir() and not params.get("files"):
        return "no annex files under data/collection/lawgo-api/files"
    return None
