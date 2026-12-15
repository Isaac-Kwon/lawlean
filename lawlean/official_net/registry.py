# SPDX-License-Identifier: Apache-2.0
"""The stages of this package: registry entries, artifacts, commands and why a pipeline step cannot run.

lawlean/platform/stages.py calls `stages(Stage, In, Out)`; the registry order is the order of `pipeline official`.
"""
from __future__ import annotations

from pathlib import Path

FILES = ("rows.jsonl", "summary.json", "README.md", "snapshot.jsonl", "steps/")
L01, L02 = "01_enumerate", "02_build_graph"

# stage id -> (title, script, command, needed cache targets, graph artifacts, needs units, extra parameters)
ITEMS = {
    "official_batch_corpus": ("Corpus version of the submitted batches", "official_batch_corpus.py",
                              "official-batch-corpus", ("eflawList", "delHst"), (), False, ("batch_laws", "batch_plan")),
    "official_repealed": ("Pinned laws missing from the current law list", "official_repealed.py",
                          "official-repealed", ("lawList", "eflawList", "delHst"), (), False, ("date",)),
    "official_deleted_refs": ("References to repealed or deleted instruments", "official_deleted_refs.py",
                              "official-deleted-refs", ("eflawList", "delHst", "lsDelegated"),
                              ("edges",), True, ("date",)),
    "official_cross_ministry": ("Delegation across ministries", "official_cross_ministry.py",
                                "official-cross-ministry", ("lawList", "admrulList", "lsDelegated"), (), False, ()),
    "official_relation_types": ("Relation types between laws and the citation graph", "official_relation_types.py",
                                "official-relation-types", ("lsRlt",), ("law_graph",), False, ()),
    "official_lex_specialis": ("Special and general law pairs", "official_lex_specialis.py", "official-lex-specialis",
                               ("lsRlt",), ("edges", "terms", "law_graph"), True, ()),
}
DOC = {
    "official_batch_corpus": ("Laws whose version in the batch corpus differs from the pin.",
                              "배치 말뭉치의 버전이 고정 버전과 다른 법령."),
    "official_repealed": ("Pinned laws the current law list lacks, with the reason and date.",
                          "현행 법령 목록에 없는 고정 법령과 그 사유, 날짜."),
    "official_deleted_refs": ("References to repealed or deleted instruments, dated.", "폐지·삭제된 대상에 대한 인용과 날짜."),
    "official_cross_ministry": ("Delegations from one ministry's statute to another's instrument.",
                                "한 부처의 법령에서 다른 부처의 규정으로 가는 위임."),
    "official_relation_types": ("Related-law roles of law.go.kr against the citation graph.",
                                "국가법령정보의 관련 법령 관계와 인용 그래프의 비교."),
    "official_lex_specialis": ("Special and general law pairs with their evidence.", "특별법과 일반법의 쌍과 근거."),
}
PARAMS = {
    "date": {"type": "string", "pattern": "^[0-9]{8}$",
             "description": "Reference date, YYYYMMDD; default: the corpus pin date."},
    "batch_laws": {"type": "string",
                   "description": "`laws.jsonl` of the corpus the batches were made from; default: the legacy `out/` folder."},
    "batch_plan": {"type": "string", "description": "`plan.tsv` of the batch run: adds the articles sent per law."},
    "snapshot": {"type": "string",
                 "description": "Read only the cache files an earlier run recorded (run id, directory or file)."},
}
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, graph, units, params) in ITEMS.items():
        inputs = [In("laws", L01), *([In("units", L01)] if units else []), *[In(g, L02) for g in graph]]
        if sid == "official_deleted_refs":
            inputs += [In("graph_report", L02, False), In("analysis", "03_analyses", False)]
        args = ["--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
                "--runs", "{runs_dir}", "--plain", *(["--graph", "{work_dir}"] if graph and sid != "official_batch_corpus" else [])]
        for p in (*params, "snapshot"):
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(sid, title, script, args, inputs=inputs, outputs=[Out(sid), Out("view", optional=True)],
                         params={p: PARAMS[p] for p in (*params, "snapshot")}))
    return out


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data it reads is not there)."""
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).glob("*.json"))]
    if missing:
        return "not collected: " + ", ".join(missing)
    if sid == "official_batch_corpus" and not params.get("batch_laws"):
        from lawlean.platform import config
        if not (config.repo_root() / "out" / "laws.jsonl").is_file():
            return "no laws.jsonl of the batch corpus (out/laws.jsonl of the checkout)"
    return None
