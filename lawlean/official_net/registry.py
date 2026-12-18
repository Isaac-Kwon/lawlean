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
    # LG4 (second batch)
    "official_delegation_agreement": ("Delegation agreement per class", "official_delegation_agreement.py",
                                      "official-delegation-agreement", ("lsDelegated",), ("edges",), False, ()),
    "official_notice_delegation": ("Delegations to admin rules (고시) and their resolution",
                                   "official_notice_delegation.py", "official-notice-delegation",
                                   ("lsDelegated",), ("edges",), False, ()),
    "official_ordinance_delegation": ("Statute articles and the ordinance articles law.go.kr links to them",
                                      "official_ordinance_delegation.py", "official-ordinance-delegation",
                                      ("lnkLsOrdJo",), (), False, ()),
    "official_redelegation": ("Re-delegation candidates", "official_redelegation.py", "official-redelegation",
                              ("lawList", "lsDelegated"), ("edges",), False, ()),
    "official_delegation_depth": ("Delegation chain depth and fan-out", "official_delegation_depth.py",
                                  "official-delegation-depth", ("lawList", "lsDelegated"), (), False, ()),
    "official_citation_marks": ("Citations marked in the delegation answers", "official_citation_marks.py",
                                "official-citation-marks", ("lawList", "lsDelegated"), ("edges",), False, ()),
}
# stage id -> inputs of other stages beyond the graph artifacts: (artifact, producing stage, required)
EXTRA_INPUTS = {"official_ordinance_delegation": (("units_ordinance", "01b_enumerate_ext", True),)}
EXTRA_ARGS = {"official_notice_delegation": ["--admrule", "{data_dir}/admrule-kr"]}
CORPORA = {"official_notice_delegation": ("admrule-kr",)}
COMMON = ("laws", "sample")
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
    "official_delegation_agreement": ("Delegations per article and class: law.go.kr against the graph, with precision and recall.",
                                      "조문·유형별 위임: 법제처 목록과 그래프의 비교, 정밀도와 재현율."),
    "official_notice_delegation": ("Delegations to admin rules: how many resolve to admrule-kr, and 고시 delegations of the text without an official row.",
                                   "행정규칙 위임이 admrule-kr에 연결되는 정도와 법제처 행이 없는 본문의 고시 위임."),
    "official_ordinance_delegation": ("Statute article to ordinance article links, checked against the ordinance text.",
                                      "법령 조문과 조례 조문의 연결을 조례 본문과 대조."),
    "official_redelegation": ("Decree articles that delegate onward where the act names only the decree.",
                              "법률이 시행령까지만 정했는데 시행령이 다시 하위에 위임하는 조문."),
    "official_delegation_depth": ("Depth and fan-out of delegation chains from act to ordinance.",
                                  "법률에서 자치법규까지 위임 사슬의 깊이와 팬아웃."),
    "official_citation_marks": ("Laws that law.go.kr marks as cited in delegation answers, against our citations.",
                                "법제처가 위임 답변에서 인용으로 표시한 법령과 그래프 인용의 비교."),
}
PARAMS = {
    "date": {"type": "string", "pattern": "^[0-9]{8}$",
             "description": "Reference date, YYYYMMDD; default: the corpus pin date."},
    "batch_laws": {"type": "string",
                   "description": "`laws.jsonl` of the corpus the batches were made from; default: the legacy `out/` folder."},
    "batch_plan": {"type": "string", "description": "`plan.tsv` of the batch run: adds the articles sent per law."},
    "snapshot": {"type": "string",
                 "description": "Read only the cache files an earlier run recorded (run id, directory or file)."},
    "laws": {"type": "array", "items": {"type": "string"},
             "description": "Restrict to these laws (uid or title)."},
    "sample": {"type": "integer", "minimum": 0,
               "description": "Also write this many seeded rows to sample.jsonl for hand judgement."},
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
# LG10: A8 B6 B10 E7 F2 (each item appends here)
ITEMS.update({
    "official_list_topics": ("Topics of list-only interpretations", "official_list_topics.py", "official-list-topics",
                             ("ntsCgmExpcList",), (), False, ("laws", "sample")),
    "official_annex_sanctions": ("Duties sanctioned through an annex", "official_annex_sanctions.py",
                                 "official-annex-sanctions", ("licbyl",), (), False, ("laws", "sample")),
    "official_hierarchy": ("Law hierarchy against law.go.kr lsStmd", "official_hierarchy.py", "official-hierarchy",
                           ("lsStmd",), (), False, ("laws", "sample")),
    "official_rule_amendments": ("What the latest amendment of each rule changed", "official_rule_amendments.py",
                                 "official-rule-amendments", ("admrulOldAndNew",), (), False, ("laws", "sample")),
    "official_amendment_content": ("What the latest amendment of each law changed", "official_amendment_content.py",
                                   "official-amendment-content", ("oldAndNew",), (), False, ("laws", "sample")),
})
EXTRA_INPUTS["official_annex_sanctions"] = (("analysis", "03_analyses", True),)     # unsanctioned_duties.csv
EXTRA_ARGS["official_annex_sanctions"] = ["--graph", "{work_dir}"]
DOC.update({
    "official_list_topics": ("Title topics of the ministry interpretations whose bodies are not collected (moef, nts).",
                             "본문 없이 목록만 수집한 부처 해석례의 제목 주제 통계."),
    "official_annex_sanctions": ("Unsanctioned duty articles of laws whose annexes (by title) set fines or dispositions.",
                                 "제재가 없다고 나온 의무 조문 중 과태료·처분 기준 별표가 있는 법령의 것."),
    "official_hierarchy": ("Parents of laws in our graph against the official hierarchy tree, and parentless decrees and orders.",
                           "우리 그래프의 상위법과 법제처 체계도의 비교, 상위법이 없는 시행령·부령."),
    "official_rule_amendments": ("Old/new article pairs of the latest amendment of administrative rules, classified (partial data).",
                                 "행정규칙의 최근 개정 신구조문 대비를 분류(일부 데이터)."),
    "official_amendment_content": ("Old/new article pairs of the latest amendment of each law: wording, numbering or substantive.",
                                   "법령별 최근 개정의 신구조문 대비를 문구·번호·실질 변경으로 분류."),
})
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}

# LG9: A5 H1 (third batch)
ITEMS.update({
    "official_local_coverage": ("Local implementation coverage of delegating statute articles", "official_local_coverage.py",
                                "official-local-coverage", ("lsDelegated", "lnkLsOrdJo", "ordinList"), (), False, ()),
    "official_ordinance_reasons": ("Amendment reasons of ordinances", "official_ordinance_reasons.py",
                                   "official-ordinance-reasons", ("ordin", "ordinList"), (), False, ()),
})
DOC.update({
    "official_local_coverage": ("For each statute article that delegates to ordinances, how many local governments have a linked ordinance (partial data).",
                                "조례에 위임하는 법령 조문마다 연결된 자치법규가 있는 지자체 수(부분 데이터)."),
    "official_ordinance_reasons": ("Reasons of ordinance amendments, classified by pinned rules (statute change, other body, own policy; partial data).",
                                   "자치법규 제개정 이유의 규칙 기반 분류(상위법 개정 반영, 자체 정책 등; 부분 데이터)."),
})
ART.update({sid: FILES for sid in ("official_local_coverage", "official_ordinance_reasons")})
ARTIFACT_DOC.update({k: DOC[k] for k in ("official_local_coverage", "official_ordinance_reasons")})
STAGE_COMMANDS.update({sid: ("analysis", ITEMS[sid][2]) for sid in ("official_local_coverage", "official_ordinance_reasons")})


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, graph, units, params) in ITEMS.items():
        inputs = [In("laws", L01), *([In("units", L01)] if units else []), *[In(g, L02) for g in graph],
                  *[In(a, st, req) for a, st, req in EXTRA_INPUTS.get(sid, ())]]
        if sid == "official_deleted_refs":
            inputs += [In("graph_report", L02, False), In("analysis", "03_analyses", False)]
        if sid == "official_rule_pins":
            inputs += [In("docs_admrule", _L01B), In("docs_ordinance", _L01B)]
        args = ["--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
                "--runs", "{runs_dir}", "--plain", *(["--graph", "{work_dir}"] if graph and sid != "official_batch_corpus" else []),
                *EXTRA_ARGS.get(sid, [])]
        for p in (*params, "snapshot", *COMMON):
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(sid, title, script, args, inputs=inputs, outputs=[Out(sid), Out("view", optional=True)],
                         params={p: PARAMS[p] for p in (*params, "snapshot", *COMMON)}, corpora=CORPORA.get(sid, ())))
    return out


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data it reads is not there)."""
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).rglob("*.json"))]   # some targets are sharded (admrul/00/…)
    if missing:
        return "not collected: " + ", ".join(missing)
    if sid == "official_notice_delegation" and not Path(cfg.data, "admrule-kr").is_dir():
        return "no admrule-kr checkout in the data directory"
    if sid == "official_batch_corpus" and not params.get("batch_laws"):
        from lawlean.platform import config
        if not (config.repo_root() / "out" / "laws.jsonl").is_file():
            return "no laws.jsonl of the batch corpus (out/laws.jsonl of the checkout)"
    return None
