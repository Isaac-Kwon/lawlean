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

# LG5: B3 B4 B8 B9 C4 F3 H3
_L01B = "01b_enumerate_ext"
ITEMS.update({
    "official_article_dates": ("Article-level effective dates", "official_article_dates.py", "official-article-dates",
                               ("eflawList", "eflaw"), (), False, ("date", "laws", "sample")),
    "official_renumbering": ("Article renumbering", "official_renumbering.py", "official-renumbering",
                             ("eflawList", "eflaw"), ("edges",), True, ("date", "versions", "laws", "sample")),
    "official_amend_stats": ("Amendment statistics", "official_amend_stats.py", "official-amend-stats",
                             ("eflawList",), (), False, ("date", "laws", "sample")),
    "official_rule_pins": ("Pin freshness of rules and ordinances", "official_rule_pins.py", "official-rule-pins",
                           ("admrulList", "ordinList"), (), False, ("laws", "sample")),
    "official_english_lag": ("Lag of the English versions", "official_english_lag.py", "official-english-lag",
                             ("elawList", "eflawList"), (), False, ("date", "laws", "sample")),
    "official_annex_stats": ("Annex counts per instrument", "official_annex_stats.py", "official-annex-stats",
                             ("licbyl",), (), False, ("laws", "sample")),
    "official_rule_owners": ("Ownership and contacts of administrative rules", "official_rule_owners.py",
                             "official-rule-owners", ("admrulList", "admrul"), (), False, ("laws", "sample")),
})
DOC.update({
    "official_article_dates": ("Articles with their own effective date, and what a pending version changes.",
                               "조문별 시행일과 시행 예정 버전이 바꾸는 조문."),
    "official_renumbering": ("References that still cite the old number of a moved article.",
                             "이동된 조문의 옛 번호를 그대로 인용하는 곳."),
    "official_amend_stats": ("Amendment counts per law, ministry and year, by kind.", "법령·부처·연도별 개정 통계."),
    "official_rule_pins": ("Pinned rules and ordinances older than the law.go.kr list.",
                           "목록보다 오래된 행정규칙·자치법규 고정본."),
    "official_english_lag": ("How far English versions lag the Korean text.", "영문본이 한글 본문보다 뒤처진 정도."),
    "official_annex_stats": ("Annex tables and forms per law, rule and ordinance.", "규정별 별표·서식 수."),
    "official_rule_owners": ("Responsible body and department of administrative rules.", "행정규칙의 소관부처와 담당부서."),
})
PARAMS.setdefault("laws", {"type": "array", "items": {"type": "string"},
                           "description": "Restrict to these laws (uid, law id or title)."})
PARAMS.setdefault("sample", {"type": "integer", "minimum": 0,
                             "description": "Also write this many seeded rows to sample.jsonl for hand judgement."})
PARAMS["versions"] = {"type": "string", "enum": ["latest", "all"],
                      "description": "Bodies to read per law: the version in force, or every cached version."}
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, graph, units, params) in ITEMS.items():
        inputs = [In("laws", L01), *([In("units", L01)] if units else []), *[In(g, L02) for g in graph]]
        if sid == "official_deleted_refs":
            inputs += [In("graph_report", L02, False), In("analysis", "03_analyses", False)]
        if sid == "official_rule_pins":
            inputs += [In("docs_admrule", _L01B), In("docs_ordinance", _L01B)]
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
